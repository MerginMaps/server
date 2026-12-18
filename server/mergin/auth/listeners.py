# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

from typing import Any

from sqlalchemy import event, inspect as sa_inspect, select
from sqlalchemy.orm import object_session

from ..audit import emit
from ..audit.listeners import actor_context, field_changes
from .events import AuthEventType
from .models import ConsolePermission, User

# Fields excluded from user.updated audit events:
#   - sensitive values that must never appear in logs (passwd, password_reset_nonce)
#   - high-frequency operational fields (last_signed_in, registration_date)
#   - lifecycle state fields covered by dedicated events (active, inactive_since)
#   - is_admin is deprecated (console access is in ConsolePermission, see user.admin_panel_access.changed)
#   - locked_until covered by the dedicated user.locked / user.unlocked events
#   - auth_version bumped only with password change, covered by user.password_* events
# frozenset prevents accidental mutation of module-level state.
_EXCLUDED_FROM_USER_UPDATED = frozenset(
    {
        "passwd",
        "password_reset_nonce",
        "last_signed_in",
        "registration_date",
        "active",
        "inactive_since",
        "is_admin",
        "locked_until",
        "auth_version",
    }
)


def _on_user_created(_mapper: Any, _connection: Any, target: User) -> None:
    """Emit USER_CREATED after a User row is inserted.

    Actor attribution:
    - Authenticated request (admin creates user): actor comes from actor_context().
    - Unauthenticated request (self-registration): no session yet, so the new user
      themselves is used as the actor rather than leaving it null.
    - No request context (Celery/system import): actor stays null to signal a system action.
    """
    ctx = actor_context()
    session = object_session(target)
    source = session.info.get("audit_user_creation_source") if session else None
    # For self-registration there is no prior actor — attribute the creation to the new user.
    if not ctx.get("actor_email") and source == "self_registration":
        ctx["actor_email"] = target.email
        ctx["actor_id"] = target.id
    emit(
        AuthEventType.USER_CREATED,
        **ctx,
        target_user_id=target.id,
        target_email=target.email,
        target_username=target.username,
        source=source,
    )


def _on_user_updated(_mapper, _connection, target):
    if object_session(target).info.get("audit_skip_user_update"):
        return
    changes = field_changes(target, _EXCLUDED_FROM_USER_UPDATED)
    if changes:
        emit(
            AuthEventType.USER_UPDATED,
            **actor_context(),
            target_user_id=target.id,
            target_email=target.email,
            **changes,
        )


def _emit_console_permission_changed(
    connection, target: ConsolePermission, old: str | None, new: str | None
) -> None:
    """Emit USER_ADMIN_PANEL_ACCESS_CHANGED for a change of user console permission.

    Actor is the signed-in console user, or none for changes made with CLI (source="cli").
    """
    session = object_session(target)
    source = session.info.get("console_permission_source") if session else None
    target_email = connection.execute(
        select(User.email).where(User.id == target.user_id)
    ).scalar()
    emit(
        AuthEventType.USER_ADMIN_PANEL_ACCESS_CHANGED,
        **actor_context(),
        target_user_id=target.user_id,
        target_email=target_email,
        old_permission=old,
        new_permission=new,
        source=source or "console",
    )


def _on_console_permission_created(_mapper, connection, target):
    _emit_console_permission_changed(connection, target, None, target.permission.value)


def _on_console_permission_updated(_mapper, connection, target):
    history = sa_inspect(target).attrs.permission.history
    if not history.has_changes():
        return
    old = history.deleted[0].value if history.deleted else None
    new = target.permission.value
    if old != new:
        _emit_console_permission_changed(connection, target, old, new)


def _on_console_permission_deleted(_mapper, connection, target):
    _emit_console_permission_changed(connection, target, target.permission.value, None)


def register_listeners():
    if event.contains(User, "after_insert", _on_user_created):
        return
    event.listen(User, "after_insert", _on_user_created)
    event.listen(User, "after_update", _on_user_updated)
    event.listen(ConsolePermission, "after_insert", _on_console_permission_created)
    event.listen(ConsolePermission, "after_update", _on_console_permission_updated)
    event.listen(ConsolePermission, "after_delete", _on_console_permission_deleted)
