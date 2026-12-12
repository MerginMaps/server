# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

from functools import wraps
from typing import Optional
from flask import abort, current_app, g, request
from flask_login import current_user
from sqlalchemy import or_

from .interfaces import WorkspaceRole
from .utils import is_valid_uuid
from ..app import db
from ..auth.models import User
from .models import Project, Upload, ProjectRole, ProjectUser


def _console_read_access(f):
    """Decorator to grant read access to any existing project if passed user has console access"""

    @wraps(f)
    def wrapper(cls, project, user):
        if (
            user.is_authenticated
            and user.has_console_access
            and ProjectPermissions.Base.check(project, user)
        ):
            return True
        return f(cls, project, user)

    return wrapper


class ProjectPermissions:
    class Base:
        @classmethod
        def check(cls, project: Project, user: User) -> bool:
            """Basic check for any permission"""
            # this means project was permanently 'removed'
            if project.storage_params is None:
                return False

            if not user.is_authenticated:
                return False

            if project.removed_at:
                return False
            return True

    class Read(Base):
        @classmethod
        @_console_read_access
        def check(cls, project, user):
            # public active projects can be access by anyone
            if project.public and not project.removed_at:
                return True

            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (project_role and project_role >= ProjectRole.READER)
                or (check_project_workspace_permissions(project, user, "read"))
            )

        @classmethod
        def query(cls, user, as_admin=True, public=True):
            query = Project.query.filter(Project.storage_params.isnot(None)).filter(
                Project.removed_at.is_(None)
            )
            if user.is_authenticated and user.has_console_access and as_admin:
                return query

            if user.is_authenticated and user.active:
                all_workspaces = current_app.ws_handler.list_user_workspaces(
                    user.username, active=True
                )
                user_workspace_ids = [
                    ws.id
                    for ws in all_workspaces
                    if ws.user_has_permissions(user, "read")
                ]
                subquery = (
                    db.session.query(ProjectUser.project_id)
                    .filter(ProjectUser.user_id == user.id)
                    .subquery()
                )
                if public:
                    query = query.filter(
                        or_(
                            Project.public.is_(True),
                            Project.workspace_id.in_(user_workspace_ids),
                            Project.id.in_(subquery),
                        )
                    )
                else:
                    query = query.filter(
                        or_(
                            Project.workspace_id.in_(user_workspace_ids),
                            Project.id.in_(subquery),
                        )
                    )
            else:
                query = query.filter(Project.public.is_(True))

            return query

    class Edit(Base):
        @classmethod
        def check(self, project, user):
            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (
                    (project_role and project_role >= ProjectRole.EDITOR)
                    or check_project_workspace_permissions(project, user, "edit")
                )
            )

    class Upload(Base):
        @classmethod
        def check(cls, project, user):
            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (
                    (project_role and project_role >= ProjectRole.WRITER)
                    or check_project_workspace_permissions(project, user, "write")
                )
            )

    class Update(Base):
        @classmethod
        def check(cls, project, user):
            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (
                    project_role is ProjectRole.OWNER
                    or check_project_workspace_permissions(project, user, "admin")
                )
            )

    class Delete(Base):
        @classmethod
        def check(cls, project, user):
            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (
                    project_role is ProjectRole.OWNER
                    or check_project_workspace_permissions(project, user, "admin")
                )
            )

    class All(Base):
        @classmethod
        def check(cls, project, user):
            project_role = project.get_role(user.id) if user.is_authenticated else None
            return super().check(project, user) and (
                (
                    project_role is ProjectRole.OWNER
                    or check_project_workspace_permissions(project, user, "admin")
                )
            )

    @classmethod
    def get_user_project_role(
        self, project: Project, user: User
    ) -> Optional[ProjectRole]:
        """Get the highest role of user for given project.
        It can be based on local project settings or some global workspace settings.
        """
        if self.All.check(project, user):
            return ProjectRole.OWNER
        if self.Upload.check(project, user):
            return ProjectRole.WRITER
        if self.Edit.check(project, user):
            return ProjectRole.EDITOR
        if self.Read.check(project, user):
            return ProjectRole.READER
        return None


def is_active_workspace(workspace):
    """
    Checks if the given workspace is active or if the current user has console (read) access.

    Args:
        workspace (Workspace): The workspace to check.

    Returns:
        bool: True if the workspace is active or the current user has console access, False otherwise.
    """
    has_console_access = (
        not current_user.is_anonymous and current_user.has_console_access
    )
    return workspace.is_active or has_console_access


def can_add_users(f):
    """Decorator to return 403 unless current user can add users with the requested role to the workspace in request body, passed on in g.workspace"""

    @wraps(f)
    def wrapper(*args, **kwargs):
        workspace = current_app.ws_handler.get(request.json.get("workspace_id"))
        if not (workspace and workspace.can_add_users(current_user)):
            abort(403)
        if request.json["role"] == WorkspaceRole.OWNER.value and not (
            workspace.user_has_permissions(current_user, "owner")
        ):
            abort(403)
        g.workspace = workspace
        return f(*args, **kwargs)

    return wrapper


def require_project(ws, project_name, permission) -> Project:
    workspace = current_app.ws_handler.get_by_name(ws)
    if not workspace:
        abort(404)
    if not is_active_workspace(workspace):
        abort(404, "Workspace doesn't exist")
    project = (
        Project.query.filter_by(name=project_name, workspace_id=workspace.id)
        .filter(Project.storage_params.isnot(None))
        .filter(Project.removed_at.is_(None))
        .first_or_404()
    )
    if not permission.check(project, current_user):
        if current_user.is_anonymous:
            abort(401)
        abort(403, "You do not have permissions for this project")
    return project


def require_project_by_uuid(
    uuid: str, permission: ProjectPermissions, scheduled=False, expose=True
) -> Project:
    """
    Retrieves a project by UUID after validating existence, workspace status, and permissions.

    Args:
        uuid (str): The unique identifier of the project.
        permission (ProjectPermissions): The permission level required to access the project.
        scheduled (bool, optional): If ``True``, bypasses the check for projects marked for deletion.
        expose (bool, optional): Controls security disclosure behavior on permission failure.
            - If `True`: Returns 403 Forbidden, or 401 to anonymous user (reveals project exists but access is denied).
            - If `False`: Returns 404 Not Found (hides project existence for security).
            Standard is that reading results in 404, while writing results in 403
    """
    if not is_valid_uuid(uuid):
        abort(404)

    project = Project.query.filter_by(id=uuid).filter(
        Project.storage_params.isnot(None)
    )
    if not scheduled:
        project = project.filter(Project.removed_at.is_(None))
    project = project.first_or_404()
    if not expose and current_user.is_anonymous and not project.public:
        # we don't want to tell anonymous user if a private project exists
        abort(404)

    workspace = project.workspace
    if not workspace:
        abort(404)
    if not is_active_workspace(workspace):
        abort(404, "Workspace doesn't exist")
    if not permission.check(project, current_user):
        if current_user.is_anonymous:
            abort(401)
        abort(403, "You do not have permissions for this project")

    return project


def check_project_permissions(
    project: Project, permission: ProjectPermissions
) -> int | None:
    """Check project permissions and return appropriate HTTP error code if check fails.
    :param project: project
    :type project: Project
    :param permission: permission to check
    :type permission: ProjectPermissions
    :return: HTTP error code if permission check fails, None otherwise
    :rtype: int | None
    """

    if not permission.check(project, current_user):
        # logged in - NO, have acccess - NONE, public project - NO
        if current_user.is_anonymous:
            # we don't want to tell anonymous user if a private project exists
            return 404
        # logged in - YES, have access - NO, public project - NO
        return 403

    return None


def get_upload_or_fail(transaction_id: str) -> Upload:
    if not is_valid_uuid(transaction_id):
        abort(404)
    upload = Upload.query.filter_by(transaction_id=transaction_id).first_or_404()
    # upload to 'removed' projects is forbidden
    if upload.project.removed_at:
        abort(404)

    if upload.user_id != current_user.id:
        abort(403, "You do not have permissions for ongoing upload")

    return upload


def projects_query(permission, as_admin=True, public=True):
    return permission.query(current_user, as_admin, public)


def check_project_workspace_permissions(project, user, permissions):
    """check if user has permission to workspace
    :param project: project
    :type project: project

    :param user: user
    :type user: User

    :param permissions: permissions to access to workspace
    :type permissions: str

    :return: whether user has desired permissions in workspace
    :rtype: bool
    """
    if user.is_anonymous or not user.active:
        return False
    workspace = project.workspace
    if not workspace:
        return False
    return workspace.user_has_permissions(user, permissions)


def check_workspace_permissions(ws, user, permissions):
    """check if user has permission to namespace

    :param ws: namespace
    :type ws: str

    :param user: user
    :type user: User

    :param permissions: permissions to access to namespace
    :type permissions: str

    :return: whether user has desired permissions in namespace
    :rtype: bool
    """
    if user.is_anonymous or not user.active:
        return False
    workspace = current_app.ws_handler.get_by_name(ws)
    if not workspace:
        return False
    return workspace.user_has_permissions(user, permissions)
