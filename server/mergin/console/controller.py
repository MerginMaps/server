# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

"""Console API endpoints.

Access is checked for all of them by check_console_access (see permissions.py) before the request
gets here: GET requests and logout need console read permission, other methods need write permission.
"""

import os
from csv import DictWriter
from datetime import datetime, time
from io import StringIO

from flask import abort, current_app, jsonify, make_response, render_template, request
from flask_login import current_user, login_user, logout_user
from flask_wtf.csrf import generate_csrf
from sqlalchemy import asc, desc, text
from sqlalchemy.orm import defer
from sqlalchemy.sql.operators import is_

from ..app import db, is_server_configured, parse_version_string
from ..audit import emit
from ..audit.listeners import actor_context, request_context
from ..auth.app import (
    authenticate,
    generate_confirmation_token,
    user_account_closed,
    user_created,
)
from ..auth.events import AuthEventType
from ..auth.forms import LoginForm, UserForm, UserRegistrationForm
from ..auth.models import (
    ConsolePermission,
    ConsolePermissionLevel,
    LoginHistory,
    User,
)
from ..auth.schemas import UserSchema
from ..stats.models import MerginStatistics, ServerCallhomeData
from ..sync.events import SyncEventType
from ..sync.models import Project
from ..sync.schemas import AdminProjectSchema
from ..sync.utils import files_size, is_valid_uuid
from ..utils import get_order_param, split_order_param


def _get_user_or_404(username: str) -> User:
    return User.query.filter(User.username == username).first_or_404("User not found")


def _user_data(user: User) -> dict:
    if not user.last_signed_in:
        last_signed_in = LoginHistory.get_users_last_signed_in([user.id])
        user.last_signed_in = last_signed_in.get(user.id)
    return UserSchema().dump(user)


# session
def login():
    """Sign in to console with username/email and password, user must have console permission"""
    form = LoginForm()
    if not form.validate():
        return jsonify(form.errors), 400

    user = authenticate(form.login.data, form.password.data)
    if not (user and user.active):
        audit_user = user or User.get_by_login(form.login.data)
        emit(
            AuthEventType.USER_LOGIN_FAILED,
            **request_context(),
            target_user_id=audit_user.id if audit_user else None,
            login=form.login.data,
            reason="account_inactive" if user else "invalid_credentials",
            login_method="password",
            app="console",
        )
        abort(401, "Invalid username or password")

    if not user.has_console_access:
        emit(
            AuthEventType.USER_LOGIN_FAILED,
            **request_context(),
            target_user_id=user.id,
            login=form.login.data,
            reason="insufficient_permissions",
            login_method="password",
            app="console",
        )
        abort(403, "You do not have access to console")

    login_user(user)
    # no db writes are allowed in maintenance mode
    if not os.path.isfile(current_app.config["MAINTENANCE_FILE"]):
        LoginHistory.add_record(user.id, request)
    emit(
        AuthEventType.USER_LOGIN_SUCCEEDED,
        actor_id=user.id,
        actor_email=user.email,
        **request_context(),
        target_user_id=user.id,
        login_method="password",
        app="console",
    )
    return _user_data(user), 200


def logout():
    """Sign out from console"""
    logout_user()
    return "", 204


def get_profile():
    """Signed-in console user with their console permission"""
    return _user_data(current_user), 200


def get_csrf():
    """New CSRF token for console requests changing data"""
    token = generate_csrf()
    response = jsonify({"csrf": token})
    response.headers.set("X-CSRF-Token", token)
    return response


def get_config():
    """Console settings needed by console frontend, only what the admin app uses"""
    cfg = {
        key.lower(): current_app.config.get(key)
        for key in current_app.config["CONSOLE_PUBLIC_KEYS"]
    }
    # major / minor / fix of running version, compared with latest version for update notice
    cfg.update(
        parse_version_string(current_app.config["VERSION"])
        or {"major": None, "minor": None, "fix": None}
    )
    cfg["server_configured"] = is_server_configured()
    # server is in read-only maintenance mode
    cfg["maintenance"] = os.path.isfile(current_app.config["MAINTENANCE_FILE"])
    return cfg, 200


# users
def list_users(page, per_page, order_by=None, descending=False, like=None):
    """Paginated list of users, optionally filtered by username, email or name"""
    users = User.query.filter(
        is_(User.username.ilike("deleted_%"), False) | is_(User.active, True)
    )
    if like:
        users = users.filter(
            User.username.ilike(f"%{like}%")
            | User.email.ilike(f"%{like}%")
            | User.first_name.ilike(f"%{like}%")
            | User.last_name.ilike(f"%{like}%")
        )

    if order_by and order_by not in User.__table__.c:
        abort(400, "Invalid order_by column")
    if order_by:
        column = User.__table__.c[order_by]
        users = users.order_by(desc(column) if descending else asc(column))
    else:
        users = users.order_by(asc(User.id))

    paginate = users.paginate(page=page, per_page=per_page)
    return {
        "items": UserSchema(many=True).dump(paginate.items),
        "count": paginate.total,
    }, 200


def create_user():
    """Create new user and send them an invitation email"""
    from ..celery import send_email_async

    form = UserRegistrationForm()
    form.username.data = User.generate_username(form.email.data)
    if not (form.is_submitted() and form.validate()):
        return jsonify(form.errors), 400

    db.session.info["audit_user_creation_source"] = "admin"
    user = User.create(form.username.data, form.email.data, form.password.data)
    user_created.send(user, source="admin")
    token = generate_confirmation_token(
        current_app, user.email, current_app.config["SECURITY_EMAIL_SALT"]
    )
    html = render_template(
        "email/user_created.html",
        confirm_url=f"confirm-email/{token}",
        user=user,
        password=form.password.data,
    )
    send_email_async.delay(
        subject="Invitation to Mergin Maps",
        html=html,
        recipients=[user.email],
        sender=current_app.config["MAIL_DEFAULT_SENDER"],
    )
    return UserSchema().dump(user), 201


def get_user(username):
    """User detail"""
    return _user_data(_get_user_or_404(username)), 200


def update_user(username):
    """Activate or deactivate user"""
    form = UserForm.from_json(request.json)
    if not form.validate_on_submit():
        return jsonify(form.errors), 400

    user = _get_user_or_404(username)
    if user.id == current_user.id and request.json.get("active") is False:
        abort(400, "You cannot deactivate your own account")
    old_active = user.active
    form.update_obj(user)
    user.inactive_since = None
    db.session.add(user)
    db.session.commit()

    if old_active and not user.active:
        emit(
            AuthEventType.USER_DEACTIVATED,
            **actor_context(),
            target_user_id=user.id,
            target_email=user.email,
        )
    elif not old_active and user.active:
        emit(
            AuthEventType.USER_RESTORED,
            **actor_context(),
            target_user_id=user.id,
            target_email=user.email,
        )
    return _user_data(user), 200


def delete_user(username):
    """Permanently remove user account (personal data are anonymized)"""
    user = _get_user_or_404(username)
    if user.id == current_user.id:
        abort(400, "You cannot delete your own account")
    if user.console_permission:
        abort(400, "Remove console permission of the user first")
    error = current_app.ws_handler.user_removal_error(user)
    if error:
        abort(400, error)

    user.inactivate()
    emit(
        AuthEventType.USER_MARKED_FOR_DELETION,
        **actor_context(),
        target_user_id=user.id,
        target_email=user.email,
        scheduled_for_deletion_at=(
            user.removal_at.isoformat() if user.removal_at else None
        ),
    )
    user_account_closed.send(user)
    emit(
        AuthEventType.USER_DELETED,
        **actor_context(),
        target_user_id=user.id,
        target_email=user.email,
    )
    user.anonymize()
    return "", 204


def _check_console_permission_change(user: User) -> None:
    """Common checks before console permission of user is changed or removed.
    As signed-in user is a console writer and cannot change themselves, at least one writer always remains.
    """
    if not current_app.config["ENABLE_SUPERADMIN_ASSIGNMENT"]:
        abort(403, "Console permissions can be changed only on the server")
    if user.id == current_user.id:
        abort(400, "You cannot change your own console permission")


def set_console_permission(username):
    """Grant or change console permission of user"""
    user = _get_user_or_404(username)
    _check_console_permission_change(user)
    if not user.active:
        abort(400, "Console permission can be granted only to active user")

    level = ConsolePermissionLevel(request.json["permission"])
    if user.console_permission:
        user.console_permission.permission = level
    else:
        db.session.add(ConsolePermission(user.id, level))
    db.session.commit()
    db.session.refresh(user)
    return _user_data(user), 200


def remove_console_permission(username):
    """Revoke console permission of user"""
    user = _get_user_or_404(username)
    _check_console_permission_change(user)
    if not user.console_permission:
        abort(404, "User does not have console permission")

    db.session.delete(user.console_permission)
    db.session.commit()
    return "", 204


# server
def get_server_usage():
    """Server storage, projects, users and workspaces counts"""
    return {
        "active_monthly_contributors": current_app.ws_handler.monthly_contributors_count(),
        "projects": Project.query.filter(Project.removed_at.is_(None)).count(),
        "storage": files_size(),
        "users": User.query.filter(
            is_(User.username.ilike("deleted_%"), False),
        ).count(),
        "workspaces": current_app.ws_handler.workspace_count(),
        "editors": current_app.ws_handler.server_editors_count(),
    }, 200


def download_report(date_from: str, date_to: str):
    """Download server usage statistics as CSV"""
    try:
        # add start and end of the day time to prevent bad filtering in db
        parsed_from = datetime.combine(
            datetime.strptime(date_from, "%Y-%m-%d"), time.min
        )
        parsed_to = datetime.combine(datetime.strptime(date_to, "%Y-%m-%d"), time.max)
    except ValueError:
        abort(400, "Invalid date format")

    stats = (
        db.session.query(MerginStatistics.created_at, MerginStatistics.data)
        .filter(MerginStatistics.created_at.between(parsed_from, parsed_to))
        .order_by(MerginStatistics.created_at.desc())
        .all()
    )
    created_column = "created_at"
    columns = list(ServerCallhomeData.__dataclass_fields__.keys()) + [created_column]
    buffer = StringIO()
    writer = DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(
        {**stat.data, created_column: datetime.isoformat(stat.created_at)}
        for stat in stats
    )
    response = make_response(buffer.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=usage-report.csv"
    response.mimetype = "text/csv"
    return response


# projects
def list_projects(page, per_page, order_params=None, like=None):
    """Paginated list of all projects including those marked for removal"""
    projects = current_app.ws_handler.projects_query(like)
    # do not fetch from db what is not needed
    projects = projects.options(
        defer(Project.storage_params),
        defer(Project.tags),
    )
    if order_params:
        order_by_params = []
        for param in order_params.split(","):
            order_param = split_order_param(param)
            if not order_param:
                continue
            if order_param.name == "workspace":
                order_by_params.append(
                    text(f"workspace_name {order_param.direction.value}")
                )
            else:
                order_by_params.append(get_order_param(Project, order_param))
        projects = projects.order_by(*order_by_params)

    paginate = projects.paginate(page=page, per_page=per_page)
    return {
        "items": AdminProjectSchema(many=True).dump(paginate.items),
        "count": paginate.total,
    }, 200


def get_project(id):
    """Project detail, including projects marked for removal"""
    if not is_valid_uuid(id):
        abort(404, "Project not found")
    row = (
        current_app.ws_handler.projects_query()
        .filter(Project.id == id)
        .first_or_404("Project not found")
    )
    return AdminProjectSchema().dump(row), 200


def _get_removable_project_or_404(id: str) -> Project:
    """Project with files (active or marked for removal), 404 if it does not exist"""
    if not is_valid_uuid(id):
        abort(404, "Project not found")
    return (
        Project.query.filter_by(id=id)
        .filter(Project.storage_params.isnot(None))
        .first_or_404()
    )


def restore_project(id):
    """Restore project marked for removal"""
    project = _get_removable_project_or_404(id)
    if not project.removed_at:
        return "", 201
    if not project.workspace.is_active:
        abort(400, "Failed to restore: Project workspace is not active")
    project.removed_at = None
    project.removed_by = None
    db.session.commit()
    emit(
        SyncEventType.PROJECT_RESTORED,
        **actor_context(),
        target_project_id=project.id,
        target_workspace_id=project.workspace_id,
        workspace_name=project.workspace.name,
        project_name=project.name,
    )
    return "", 201


def delete_project(id):
    """Permanently remove project including its files, whether it is active or marked for removal"""
    project = _get_removable_project_or_404(id)
    project.delete(removed_by=current_user.id)
    return "", 204
