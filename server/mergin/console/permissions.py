# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import os
from typing import Optional, Tuple

from flask import abort, current_app, request
from flask_login import current_user

from .config import CONSOLE_PREFIX

# console endpoints available without signing in, other editions can add more (create_console_app)
PUBLIC_PATHS = frozenset(
    f"{CONSOLE_PREFIX}/{path}" for path in ("login", "csrf", "config", "latest-version")
)
# console endpoints which do not change any data and need only read permission
READ_PATHS = frozenset((f"{CONSOLE_PREFIX}/logout",))
READ_METHODS = frozenset(("GET", "HEAD", "OPTIONS"))
# console endpoints changing data which are allowed in read-only maintenance mode,
# other editions can add more (create_console_app)
MAINTENANCE_PATHS = frozenset((f"{CONSOLE_PREFIX}/login",))


def _access_error(permission: str) -> Optional[Tuple[str, int]]:
    """Return error response if current user lacks console permission ("read" or "write")"""
    if not current_user.is_authenticated:
        return "Authentication information is missing or invalid.", 401
    if not current_user.has_console_access:
        return "You do not have access to console.", 403
    if permission == "write" and not current_user.can_write_console:
        return "You do not have write permission in console.", 403
    return None


def check_console_access():
    """Fail closed guard for all console endpoints: any non-public endpoint needs console access
    and any request changing data needs write permission, regardless of endpoint decorators.
    """
    if not request.path.startswith(CONSOLE_PREFIX + "/"):
        return None
    if request.path in current_app.config["CONSOLE_PUBLIC_PATHS"]:
        return None
    permission = (
        "read"
        if request.method in READ_METHODS or request.path in READ_PATHS
        else "write"
    )
    return _access_error(permission)


def check_maintenance():
    """Reject requests changing data in read-only maintenance mode, except signing in"""
    if (
        request.method not in READ_METHODS
        and request.path not in current_app.config["CONSOLE_MAINTENANCE_PATHS"]
        and os.path.isfile(current_app.config["MAINTENANCE_FILE"])
    ):
        abort(503, "Service unavailable due to maintenance, please try later")
