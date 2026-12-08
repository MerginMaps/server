# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import sys

import click
from flask import Flask

from ..app import db
from ..audit.listeners import audit_session_flags
from ..auth.models import ConsolePermission, ConsolePermissionLevel, User

PERMISSION_CHOICE = click.Choice([level.value for level in ConsolePermissionLevel])


def _exit_with_error(message: str):
    click.secho(f"ERROR: {message}", fg="red", err=True)
    sys.exit(1)


def _get_active_user(login: str) -> User:
    user = User.get_by_login(login)
    if not user or not user.active:
        _exit_with_error("Active user not found")
    return user


def _is_last_writer(user: User) -> bool:
    return user.can_write_console and ConsolePermission.write_users_count() <= 1


def add_commands(app: Flask):
    @app.cli.group()
    def console():
        """Console users management commands."""
        pass

    @console.command()
    @click.argument("login")
    @click.option("--permission", type=PERMISSION_CHOICE, required=True)
    def add(login: str, permission: str):  # pylint: disable=W0612
        """Grant console permission to existing user (by username or email)."""
        user = _get_active_user(login)
        if user.console_permission:
            _exit_with_error(
                f"User already has {user.console_permission_level} console permission"
            )
        with audit_session_flags(db.session, console_permission_source="cli"):
            db.session.add(
                ConsolePermission(user.id, ConsolePermissionLevel(permission))
            )
            db.session.commit()
        click.secho(
            f"User {user.username} granted {permission} console permission", fg="green"
        )

    @console.command()
    @click.argument("login")
    @click.option("--permission", type=PERMISSION_CHOICE, required=True)
    def update(login: str, permission: str):  # pylint: disable=W0612
        """Change console permission of user (by username or email)."""
        user = _get_active_user(login)
        if not user.console_permission:
            _exit_with_error("User does not have console permission")
        level = ConsolePermissionLevel(permission)
        if level is not ConsolePermissionLevel.WRITE and _is_last_writer(user):
            _exit_with_error(
                "There must be at least one user with console write permission"
            )
        with audit_session_flags(db.session, console_permission_source="cli"):
            user.console_permission.permission = level
            db.session.commit()
        click.secho(
            f"User {user.username} has now {permission} console permission", fg="green"
        )

    @console.command()
    @click.argument("login")
    @click.option(
        "--force",
        is_flag=True,
        help="Remove permission even if user is the last one with write permission.",
    )
    def remove(login: str, force: bool):  # pylint: disable=W0612
        """Revoke console permission of user (by username or email)."""
        user = User.get_by_login(login)
        if not user or not user.console_permission:
            _exit_with_error("User with console permission not found")
        if _is_last_writer(user) and not force:
            _exit_with_error(
                "User is the last one with console write permission, use --force to remove anyway"
            )
        with audit_session_flags(db.session, console_permission_source="cli"):
            db.session.delete(user.console_permission)
            db.session.commit()
        click.secho(f"Console permission of user {user.username} removed", fg="green")

    @console.command(name="list")
    def list_users():  # pylint: disable=W0612
        """List users with console permission."""
        rows = (
            db.session.query(
                User.username, User.email, User.active, ConsolePermission.permission
            )
            .join(ConsolePermission, ConsolePermission.user_id == User.id)
            .order_by(User.username)
            .all()
        )
        for username, email, active, permission in rows:
            status = "" if active else " (inactive)"
            click.echo(f"{username}\t{email}\t{permission.value}{status}")
