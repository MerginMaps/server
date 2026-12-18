# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import pytest
from unittest.mock import patch
import datetime
from flask_login import AnonymousUserMixin

from mergin.tests import DEFAULT_USER

from ..sync.permissions import (
    require_project,
    check_project_permissions,
    ProjectPermissions,
)
from ..sync.models import Project, ProjectRole
from ..auth.models import User
from ..app import db
from ..config import Configuration
from .utils import (
    add_user,
    create_project,
    create_workspace,
    login,
    logout,
)


def test_project_permissions(client, monkeypatch):
    owner = add_user("owner", "pwd")
    test_workspace = create_workspace()
    project = create_project("test_permissions", test_workspace, owner)
    project.set_role(owner.id, ProjectRole.OWNER)

    # testing owner permissions -> has all of them
    assert ProjectPermissions.Read.check(project, owner)
    assert ProjectPermissions.Upload.check(project, owner)
    assert ProjectPermissions.Delete.check(project, owner)
    assert ProjectPermissions.Update.check(project, owner)
    assert ProjectPermissions.Edit.check(project, owner)
    assert ProjectPermissions.All.check(project, owner)

    # tests console writer -> has all of them as workspace admin (CE only)
    user = User.query.filter_by(username="mergin").first()
    assert user.can_write_console
    assert ProjectPermissions.Read.check(project, user)
    assert ProjectPermissions.Upload.check(project, user)
    assert ProjectPermissions.Delete.check(project, user)
    assert ProjectPermissions.Update.check(project, user)
    assert ProjectPermissions.Edit.check(project, user)
    assert ProjectPermissions.All.check(project, user)

    # tests console reader -> has only read access
    reader = add_user("console_reader", "pwd", console_permission="read")
    assert ProjectPermissions.Read.check(project, reader)
    assert not ProjectPermissions.Upload.check(project, reader)
    assert not ProjectPermissions.Delete.check(project, reader)
    assert not ProjectPermissions.Update.check(project, reader)
    assert not ProjectPermissions.Edit.check(project, reader)
    assert not ProjectPermissions.All.check(project, reader)
    assert (
        ProjectPermissions.get_user_project_role(project, reader) == ProjectRole.READER
    )

    # tests another user in shared workspace -> by default no permissions
    user = add_user()
    assert not ProjectPermissions.Upload.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    assert not ProjectPermissions.Read.check(project, user)
    assert not ProjectPermissions.Update.check(project, user)
    assert not ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.All.check(project, user)
    assert not ProjectPermissions.get_user_project_role(project, user)

    # tests user with editor access -> has read access

    project.set_role(user.id, ProjectRole.EDITOR)
    db.session.commit()
    assert ProjectPermissions.Read.check(project, user)
    assert ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Upload.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    assert not ProjectPermissions.Update.check(project, user)
    assert ProjectPermissions.get_user_project_role(project, user) == ProjectRole.EDITOR

    # adjust global permissions
    monkeypatch.setattr(Configuration, "GLOBAL_READ", True)
    assert ProjectPermissions.Read.check(project, user)
    assert ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Upload.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    monkeypatch.setattr(Configuration, "GLOBAL_WRITE", True)
    assert ProjectPermissions.Upload.check(project, user)
    assert ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    assert not ProjectPermissions.All.check(project, user)
    monkeypatch.setattr(Configuration, "GLOBAL_ADMIN", True)
    assert ProjectPermissions.Delete.check(project, user)
    assert ProjectPermissions.All.check(project, user)

    # deactivate user -> no permissions
    user.active = False
    project.unset_role(user.id)
    db.session.commit()
    assert not ProjectPermissions.Upload.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    assert not ProjectPermissions.Read.check(project, user)
    assert not ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Update.check(project, user)
    assert not ProjectPermissions.All.check(project, user)
    assert not ProjectPermissions.get_user_project_role(project, user)

    # tests anonymous user -> only has read access if project is public
    user = AnonymousUserMixin()
    assert not ProjectPermissions.Read.check(project, user)
    project.public = True
    db.session.commit()
    assert ProjectPermissions.Read.check(project, user)
    assert not ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Update.check(project, user)
    assert not ProjectPermissions.Upload.check(project, user)
    assert ProjectPermissions.get_user_project_role(project, user) == ProjectRole.READER

    # tests inactive project (marked for removal)
    project.removed_at = datetime.datetime.utcnow()
    db.session.commit()
    user = User.query.filter_by(username="owner").first()
    assert not ProjectPermissions.Read.check(project, user)
    assert not ProjectPermissions.Edit.check(project, user)
    assert not ProjectPermissions.Upload.check(project, user)
    assert not ProjectPermissions.Delete.check(project, user)
    assert not ProjectPermissions.Update.check(project, user)
    assert not ProjectPermissions.All.check(project, user)
    assert not ProjectPermissions.get_user_project_role(project, user)

    # console users have no access to it either in main app (it is managed in console only)
    for user in User.query.filter(User.username.in_(["mergin", "console_reader"])):
        assert user.has_console_access
        assert not ProjectPermissions.Read.check(project, user)
        assert not ProjectPermissions.Upload.check(project, user)
        assert not ProjectPermissions.Delete.check(project, user)
        assert not ProjectPermissions.Update.check(project, user)
        assert not ProjectPermissions.All.check(project, user)
        assert not ProjectPermissions.Edit.check(project, user)
        assert not ProjectPermissions.get_user_project_role(project, user)


def test_check_project_permissions(client):
    """Test check_project_permissions with various permission scenarios."""
    admin = User.query.filter_by(username=DEFAULT_USER[0]).first()
    test_workspace = create_workspace()

    private_proj = create_project("batch_private", test_workspace, admin)
    public_proj = create_project("batch_public", test_workspace, admin)

    p = Project.query.get(public_proj.id)
    p.public = True
    db.session.commit()

    priv_proj = Project.query.get(private_proj.id)
    pub_proj = Project.query.get(public_proj.id)

    # First user with access to both projects
    login(client, DEFAULT_USER[0], DEFAULT_USER[1])

    with client:
        client.get("/")
        assert check_project_permissions(priv_proj, ProjectPermissions.Read) is None
        assert check_project_permissions(pub_proj, ProjectPermissions.Read) is None

    # Second user with no access to private project (ensure global perms disabled)
    with patch.object(Configuration, "GLOBAL_READ", False), patch.object(
        Configuration, "GLOBAL_WRITE", False
    ), patch.object(Configuration, "GLOBAL_ADMIN", False):
        user2 = add_user("user_batch", "password")
        login(client, user2.username, "password")

        with client:
            client.get("/")
            assert check_project_permissions(pub_proj, ProjectPermissions.Read) is None
            assert check_project_permissions(priv_proj, ProjectPermissions.Read) == 403

    # Logged-out (anonymous) user
    logout(client)

    with client:
        client.get("/")
        assert check_project_permissions(priv_proj, ProjectPermissions.Read) == 404
        assert check_project_permissions(pub_proj, ProjectPermissions.Read) is None


def test_require_project_unauthorized(client):
    """Anonymous user gets 401, logged-in user without access gets 403"""
    admin = User.query.filter_by(username=DEFAULT_USER[0]).first()
    workspace = create_workspace()
    project = create_project("private", workspace, admin)
    urls = [
        f"/v1/project/{workspace.name}/{project.name}",  # require_project
        f"/v1/project/by_uuid/{project.id}",  # require_project_by_uuid
    ]
    user = add_user("no_access", "password")
    login(client, user.username, "password")
    for url in urls:
        assert client.get(url).status_code == 403
    logout(client)
    for url in urls:
        assert client.get(url).status_code == 401
