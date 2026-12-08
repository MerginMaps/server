# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import logging
import os
from typing import List

from flask import Flask, abort, current_app, request
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from werkzeug.exceptions import HTTPException

from ..app import create_simple_app, db, load_user_from_session, mail
from ..audit import register as register_audit
from ..auth.config import Configuration as AuthConfiguration
from ..auth.listeners import register_listeners as register_auth_listeners
from ..stats.config import Configuration as StatsConfiguration
from ..sync.config import Configuration as SyncConfiguration
from ..sync.db_events import check, register_events as register_sync_events
from ..sync.limits import NoLimits
from ..sync.listeners import register_listeners as register_sync_listeners
from ..sync.project_handler import ProjectHandler
from ..sync.workspace import GlobalWorkspaceHandler
from .commands import add_commands
from .config import CONSOLE_PREFIX
from .permissions import READ_METHODS, check_console_access

# settings always passed to console frontend via /console/config
CONSOLE_PUBLIC_KEYS = [
    "ENABLE_SUPERADMIN_ASSIGNMENT",
    "MERGIN_BASE_URL",
    "DOCS_URL",
    "COLLECT_STATISTICS",
]


def register(app: Flask) -> None:
    """Register console API (CE endpoints) in Flask app"""
    app.connexion_app.add_api(
        "console/api.yaml",
        base_path=CONSOLE_PREFIX,
        options={"swagger_ui": False, "serve_spec": False},
        validate_responses=True,
    )
    # rename blueprint registered with "base_path" name, like for other modules
    app.blueprints[CONSOLE_PREFIX].name = "console"
    app.blueprints["console"] = app.blueprints.pop(CONSOLE_PREFIX)


def create_console_app(public_keys: List[str] = None) -> Flask:
    """Create standalone console Flask app.

    It serves only console endpoints under /console. It shares session cookie with main app,
    but accepts only session authentication (no bearer tokens).
    Workspace and project handlers can be replaced by other editions.
    """
    app = create_simple_app()
    for cfg in (
        AuthConfiguration,
        SyncConfiguration,
        StatsConfiguration,
    ):
        app.config.from_object(cfg)
    app.config["CONSOLE_PUBLIC_KEYS"] = CONSOLE_PUBLIC_KEYS + (public_keys or [])

    mail.init_app(app)
    CSRFProtect(app)
    login_manager = LoginManager(app)
    login_manager.user_loader(load_user_from_session)

    register_audit(app)
    register_auth_listeners()
    register_sync_listeners()
    if not event.contains(db.session, "before_commit", check):
        register_sync_events()

    app.ws_handler = GlobalWorkspaceHandler()
    app.project_handler = ProjectHandler()
    app.extensions["mergin"] = {"limits": NoLimits()}

    add_commands(app)

    @app.before_request
    def check_maintenance():
        if (
            request.method not in READ_METHODS
            and request.path != f"{CONSOLE_PREFIX}/login"
            and os.path.isfile(current_app.config["MAINTENANCE_FILE"])
        ):
            abort(503, "Service unavailable due to maintenance, please try later")

    app.before_request(check_console_access)

    @app.errorhandler(Exception)
    def handle_exception(e):
        """Log unhandled exceptions, pass through HTTP errors"""
        if isinstance(e, HTTPException):
            return e
        logging.error(f"HTTP 500: (console|path={request.path}): ", exc_info=True)
        abort(500)

    register(app)
    return app
