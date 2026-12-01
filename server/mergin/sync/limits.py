# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

from abc import ABC, abstractmethod
from functools import wraps
from typing import Optional

from flask import current_app, g, request

from ..app import ResponseError
from .interfaces import AbstractWorkspace, WorkspaceRole


class LimitsHandler(ABC):
    """Workspace limit checks, each returns an error if the action exceeds the limits"""

    @abstractmethod
    def can_add_workspace_member(
        self, workspace: AbstractWorkspace, role: WorkspaceRole, email: str
    ) -> Optional[ResponseError]:
        pass


class NoLimits(LimitsHandler):
    """CE default: no limits"""

    def can_add_workspace_member(self, workspace, role, email):
        return None


def workspace_member_limits(f):
    """Decorator to return 422 if g.workspace has no room for the member in request body, use it under can_add_users"""

    @wraps(f)
    def wrapper(*args, **kwargs):
        error = current_app.extensions["mergin"]["limits"].can_add_workspace_member(
            g.workspace, WorkspaceRole(request.json["role"]), request.json["email"]
        )
        if error:
            return error.response(422)
        return f(*args, **kwargs)

    return wrapper
