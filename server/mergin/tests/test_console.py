# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import json
import os
from dataclasses import asdict
from datetime import datetime, timezone

import pytest
import yaml

from ..app import db
from ..auth.app import generate_bearer_token
from ..auth.events import AuthEventType
from ..auth.models import (
    ConsolePermission,
    ConsolePermissionLevel,
    LoginHistory,
    User,
)
from ..console.permissions import MAINTENANCE_PATHS, PUBLIC_PATHS
from ..stats.models import MerginStatistics, ServerCallhomeData
from ..stats.tasks import save_statistics
from ..sync.events import SyncEventType
from ..sync.models import Project, ProjectRole
from . import DEFAULT_USER, json_headers, test_project, test_workspace_id
from .utils import (
    add_user,
    create_project,
    create_workspace,
    login,
    login_to_console,
    upload_file_to_project,
)

CONSOLE_SPEC = os.path.join(
    os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "console", "api.yaml"
)


def _console_operations():
    """All (method, path, operationId) defined in console API spec"""
    with open(CONSOLE_SPEC) as f:
        spec = yaml.safe_load(f)
    for path, item in spec["paths"].items():
        for method, operation in item.items():
            if method in ("get", "post", "put", "patch", "delete"):
                yield method, f"/console{path}", operation["operationId"]


def _refresh(user: User) -> User:
    """Reload user changed by console app (it uses its own db session)"""
    db.session.expire_all()
    return db.session.get(User, user.id)


# ---------------------------------------------------------------------------
# Session and access
# ---------------------------------------------------------------------------

test_login_data = [
    ({"login": "mergin", "password": "ilovemergin"}, 200),
    ({"login": "mergin@mergin.com", "password": "ilovemergin"}, 200),
    ({"login": "mergin", "password": "ilovemergi"}, 401),
    ({"login": "mergin"}, 400),
    ({"login": "user", "password": "user"}, 403),
    ({"login": "reader", "password": "reader"}, 200),
    ({"login": "inactive", "password": "inactive"}, 401),
]


@pytest.mark.parametrize("data,expected", test_login_data)
def test_login(console_app, data, expected):
    add_user("user", "user")
    add_user("reader", "reader", console_permission="read")
    inactive = add_user("inactive", "inactive", console_permission="write")
    inactive.active = False
    db.session.commit()

    client = console_app.test_client()
    resp = client.post("/console/login", data=json.dumps(data), headers=json_headers)
    assert resp.status_code == expected
    if expected == 200:
        assert resp.json["console_permission"] in ("read", "write")
        assert client.get_cookie("session")
        assert client.get("/console/profile").status_code == 200


def test_login_audit(console_app, console_audit):
    add_user("user", "user")
    client = console_app.test_client()
    login_to_console(client, *DEFAULT_USER)
    e = console_audit.one(AuthEventType.USER_LOGIN_SUCCEEDED)
    assert e.metadata["app"] == "console"

    client.post("/console/login", json={"login": "user", "password": "user"})
    e = console_audit.one(AuthEventType.USER_LOGIN_FAILED)
    assert e.metadata["reason"] == "insufficient_permissions"


def test_logout(console_client):
    assert console_client.get("/console/profile").status_code == 200
    assert console_client.post("/console/logout").status_code == 204
    assert console_client.get("/console/profile").status_code == 401


def test_read_user_logout(console_app):
    add_user("reader", "reader", console_permission="read")
    client = console_app.test_client()
    login_to_console(client, "reader", "reader")
    assert client.post("/console/logout").status_code == 204


def test_maintenance(console_app, console_client, tmp_path, monkeypatch):
    """In maintenance mode console is read-only, except sign in which is recorded"""
    maintenance_file = tmp_path / "maintenance"
    maintenance_file.touch()
    monkeypatch.setitem(console_app.config, "MAINTENANCE_FILE", str(maintenance_file))
    assert console_client.get("/console/config").json["maintenance"] is True
    assert console_client.get("/console/users").status_code == 200
    assert console_client.post("/console/users", json={}).status_code == 503
    user = User.query.filter_by(username=DEFAULT_USER[0]).first()
    history_count = LoginHistory.query.filter_by(user_id=user.id).count()
    login_to_console(console_app.test_client(), *DEFAULT_USER)
    assert LoginHistory.query.filter_by(user_id=user.id).count() == history_count + 1


def test_extra_guard_paths(console_app, console_client, tmp_path, monkeypatch):
    """Paths added by other editions via create_console_app are public or allowed in maintenance"""
    assert console_app.config["CONSOLE_PUBLIC_PATHS"] == PUBLIC_PATHS
    assert console_app.config["CONSOLE_MAINTENANCE_PATHS"] == MAINTENANCE_PATHS
    anonymous = console_app.test_client()
    assert anonymous.get("/console/users").status_code == 401
    monkeypatch.setitem(
        console_app.config, "CONSOLE_PUBLIC_PATHS", PUBLIC_PATHS | {"/console/users"}
    )
    assert anonymous.get("/console/users").status_code == 200

    maintenance_file = tmp_path / "maintenance"
    maintenance_file.touch()
    monkeypatch.setitem(console_app.config, "MAINTENANCE_FILE", str(maintenance_file))
    assert console_client.post("/console/users", json={}).status_code == 503
    monkeypatch.setitem(
        console_app.config,
        "CONSOLE_MAINTENANCE_PATHS",
        MAINTENANCE_PATHS | {"/console/users"},
    )
    assert console_client.post("/console/users", json={}).status_code == 400


def test_latest_version(console_app, console_client, monkeypatch):
    class _Resp:
        ok = True

        @staticmethod
        def json():
            return {"ce": {"version": "2030.1.2", "info_url": "https://example.com"}}

    monkeypatch.setattr("mergin.controller.requests.get", lambda url: _Resp())
    resp = console_client.get("/console/latest-version")
    assert resp.status_code == 200
    assert (resp.json["major"], resp.json["minor"], resp.json["fix"]) == (2030, 1, 2)
    # public as /v1/latest-version, it is shown on sign in page too
    assert console_app.test_client().get("/console/latest-version").status_code == 200


def test_public_endpoints(console_app):
    client = console_app.test_client()
    resp = client.get("/console/csrf")
    assert resp.status_code == 200
    assert resp.json["csrf"] == resp.headers["X-CSRF-Token"]
    resp = client.get("/console/config")
    assert resp.status_code == 200
    # only settings used by admin app
    assert set(resp.json.keys()) == {
        "enable_superadmin_assignment",
        "mergin_base_url",
        "docs_url",
        "collect_statistics",
        "server_configured",
        "major",
        "minor",
        "fix",
        "maintenance",
    }
    assert resp.json["maintenance"] is False
    assert resp.json["enable_superadmin_assignment"] is True
    assert client.get("/console/profile").status_code == 401
    assert client.get("/console/users").status_code == 401


def test_shared_session_from_main_app(client, console_app):
    """Session from main app login is valid in console for console users only"""
    console = console_app.test_client()
    main_session = client.get_cookie("session", domain="localhost.localdomain")
    assert main_session
    console.set_cookie("session", main_session.value)
    assert console.get("/console/profile").status_code == 200

    add_user("user", "user")
    login(client, "user", "user")
    user_session = client.get_cookie("session", domain="localhost.localdomain")
    console.set_cookie("session", user_session.value)
    assert console.get("/console/profile").status_code == 403


def test_shared_session_from_console(app, console_client):
    """Session from console login is valid in main app"""
    console_session = console_client.get_cookie("session")
    assert console_session
    main = app.test_client()
    main.set_cookie("session", console_session.value, domain="localhost.localdomain")
    assert main.get("/v1/user/profile").status_code == 200


def test_bearer_token_not_accepted(app, console_app):
    user = User.query.filter_by(username=DEFAULT_USER[0]).first()
    token, _ = generate_bearer_token(app, user, 3600)
    client = console_app.test_client()
    resp = client.get("/console/profile", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_csrf(console_app, monkeypatch):
    monkeypatch.setitem(console_app.config, "WTF_CSRF_ENABLED", True)
    client = console_app.test_client()
    data = {"login": DEFAULT_USER[0], "password": DEFAULT_USER[1]}
    assert client.post("/console/login", json=data).status_code == 400
    token = client.get("/console/csrf").json["csrf"]
    resp = client.post("/console/login", json=data, headers={"X-CSRF-Token": token})
    assert resp.status_code == 200


def test_permission_revoked(console_client):
    """Console access is checked on every request, removed permission applies immediately"""
    user = User.query.filter_by(username=DEFAULT_USER[0]).first()
    assert console_client.get("/console/profile").status_code == 200
    user.console_permission.permission = ConsolePermissionLevel.READ
    db.session.commit()
    assert console_client.get("/console/profile").json["console_permission"] == "read"
    assert console_client.post("/console/users", json={}).status_code == 403
    db.session.delete(user.console_permission)
    db.session.commit()
    assert console_client.get("/console/profile").status_code == 403
    db.session.add(ConsolePermission(user.id, ConsolePermissionLevel.WRITE))
    user.active = False
    db.session.commit()
    assert console_client.get("/console/profile").status_code == 401


def _call_console_operations(client, skip=()):
    """Call every non-public console operation (except skipped paths), yield (method, path, response)"""
    for method, path, _ in _console_operations():
        if path in PUBLIC_PATHS or path in skip:
            continue
        path = path.replace("{username}", DEFAULT_USER[0]).replace(
            "{id}", "00000000-0000-0000-0000-000000000000"
        )
        yield method, path, getattr(client, method)(path, json={})


def test_no_console_access(console_app):
    """Every non-public console endpoint is protected by check_console_access guard"""
    client = console_app.test_client()
    for method, path, resp in _call_console_operations(client):
        assert resp.status_code == 401, f"{method} {path}"

    # signed-in user whose console permission was removed
    user = add_user("former", "former", console_permission="write")
    login_to_console(client, "former", "former")
    db.session.delete(user.console_permission)
    db.session.commit()
    for method, path, resp in _call_console_operations(client):
        assert resp.status_code == 403, f"{method} {path}"


def test_read_user_access(console_app):
    """Console reader can call any GET endpoint but no endpoint changing data"""
    add_user("reader", "reader", console_permission="read")
    client = console_app.test_client()
    login_to_console(client, "reader", "reader")
    for method, path, resp in _call_console_operations(
        client, skip=("/console/logout",)
    ):
        if method == "get":
            assert resp.status_code != 403, path
        else:
            assert resp.status_code == 403, f"{method} {path}"


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

test_user_reg_data = [
    ("test@test.com", "#pwd1234", 201),
    ("test.com", "#pwd1234", 400),  # invalid email
    (" tests@test.com  ", "#pwd1234", 201),  # whitespace to be removed
    (" mergin@mergin.com  ", "#pwd1234", 400),  # existing user
    (" merGIN@mergin.com  ", "#pwd1234", 400),  # existing user, case insensitive
    ("test@test.com", "#pwd123", 400),  # invalid password
]


@pytest.mark.parametrize("email,pwd,expected", test_user_reg_data)
def test_create_user(console_client, email, pwd, expected):
    data = {"email": email, "password": pwd, "confirm": pwd}
    resp = console_client.post("/console/users", json=data)
    assert resp.status_code == expected
    if expected == 201:
        user = User.query.filter_by(email=email.strip()).first()
        assert user
        assert user.active
        assert not user.verified_email  # awaits user confirmation
        assert not user.console_permission
        assert resp.json["console_permission"] is None


def test_list_users(console_client):
    add_user("alice", "tests")
    add_user("bob", "tests", console_permission="read")
    # username starts 'deleted_' but is active -> should be listed
    deleted_active = add_user("deleted_active", "tests")
    # user is inactive but username does not start 'deleted_' -> should be listed
    user_inactive = add_user("user_inactive", "user_inactive")
    user_inactive.active = False
    # username starts 'deleted_' and is inactive -> should not be listed
    deleted_inactive = add_user("deleted_inactive", "deleted_inactive")
    deleted_inactive.active = False
    db.session.commit()

    url = "/console/users?page=1&per_page=10"
    resp = console_client.get(url)
    usernames = [user["username"] for user in resp.json["items"]]
    assert resp.json["count"] == 5
    assert resp.json["items"][0]["username"] == "mergin"
    assert resp.json["items"][0]["console_permission"] == "write"
    assert user_inactive.username in usernames
    assert deleted_active.username in usernames
    assert deleted_inactive.username not in usernames
    # order by username
    resp = console_client.get(url + "&order_by=username")
    assert resp.json["items"][0]["username"] == "alice"
    assert console_client.get(url + "&order_by=foo").status_code == 400
    # exact match with username
    resp = console_client.get(url + "&like=bob")
    assert resp.json["count"] == 1
    assert resp.json["items"][0]["console_permission"] == "read"
    # ilike search with email
    resp = console_client.get(url + "&like=@mergin.com")
    assert resp.json["count"] == 5
    # invalid paging
    assert console_client.get("/console/users?page=2&per_page=10").status_code == 404


def test_get_user(console_client):
    user = add_user("alice", "tests")
    resp = console_client.get(f"/console/users/{user.username}")
    assert resp.status_code == 200
    assert resp.json["username"] == "alice"
    assert resp.json["console_permission"] is None
    assert console_client.get("/console/users/unknown").status_code == 404


def test_update_user(console_client, console_audit):
    user = add_user("alice", "tests")
    url = f"/console/users/{user.username}"
    resp = console_client.patch(url, json={"active": False})
    assert resp.status_code == 200
    assert not _refresh(user).active
    assert console_audit.one(AuthEventType.USER_DEACTIVATED).target_user_id == user.id

    resp = console_client.patch(url, json={"active": True})
    assert resp.status_code == 200
    assert _refresh(user).active
    assert console_audit.one(AuthEventType.USER_RESTORED).target_user_id == user.id

    # console permission is not changed with user update
    resp = console_client.patch(url, json={"is_admin": True})
    assert resp.status_code == 400
    # console user cannot deactivate themselves
    resp = console_client.patch(
        f"/console/users/{DEFAULT_USER[0]}", json={"active": False}
    )
    assert resp.status_code == 400


def test_delete_user(console_client, console_audit):
    user = add_user("tests", "tests")
    resp = console_client.delete(f"/console/users/{user.username}")
    assert resp.status_code == 204
    db.session.expire_all()
    assert not User.query.filter_by(username="tests").count()
    user = db.session.get(User, user.id)
    assert user.username.startswith("deleted_") and not user.active
    assert (
        console_audit.one(AuthEventType.USER_MARKED_FOR_DELETION).target_user_id
        == user.id
    )
    e = console_audit.one(AuthEventType.USER_DELETED)
    assert e.target_user_id == user.id
    assert e.metadata["target_email"] == "tests@mergin.com"

    assert console_client.delete("/console/users/tests").status_code == 404
    # user with console permission or themselves cannot be deleted
    add_user("reader", "reader", console_permission="read")
    assert console_client.delete("/console/users/reader").status_code == 400
    assert console_client.delete(f"/console/users/{DEFAULT_USER[0]}").status_code == 400


def test_delete_user_removal_error(console_client, console_app, monkeypatch):
    """Workspace handler can refuse to remove user (e.g. the only owner of workspace)"""
    user = add_user("tests", "tests")
    monkeypatch.setattr(
        console_app.ws_handler, "user_removal_error", lambda user: "Still an owner"
    )
    resp = console_client.delete(f"/console/users/{user.username}")
    assert resp.status_code == 400
    assert resp.json["detail"] == "Still an owner"
    assert _refresh(user).active


def test_closed_account_by_user(console_client, client):
    """User closed their account and console admin re-enables, bans and deletes it"""
    user = add_user("alice", "pwd")
    login(client, "alice", "pwd")
    assert client.delete("/v1/user").status_code == 204
    resp = console_client.get(f"/console/users/{user.username}")
    assert resp.json["scheduled_removal"]
    # email is still occupied
    data = {"email": user.email, "password": "Pwd123###", "confirm": "Pwd123###"}
    assert console_client.post("/console/users", json=data).status_code == 400
    # console admin can re-enable account
    url = f"/console/users/{user.username}"
    assert console_client.patch(url, json={"active": True}).status_code == 200
    user = _refresh(user)
    assert user.active and not user.inactive_since
    # and ban user
    assert console_client.patch(url, json={"active": False}).status_code == 200
    user = _refresh(user)
    assert not user.active and not user.inactive_since


# ---------------------------------------------------------------------------
# Console permissions
# ---------------------------------------------------------------------------


def test_set_console_permission(console_client, console_audit):
    user = add_user("alice", "tests")
    url = f"/console/users/{user.username}/console-permission"
    resp = console_client.put(url, json={"permission": "read"})
    assert resp.status_code == 200
    assert resp.json["console_permission"] == "read"
    assert _refresh(user).console_permission_level == "read"
    e = console_audit.one(AuthEventType.USER_ADMIN_PANEL_ACCESS_CHANGED)
    assert e.target_user_id == user.id
    assert e.actor_email == f"{DEFAULT_USER[0]}@mergin.com"
    assert e.metadata["old_permission"] is None
    assert e.metadata["new_permission"] == "read"
    assert e.metadata["source"] == "console"

    console_audit.events.clear()
    resp = console_client.put(url, json={"permission": "write"})
    assert resp.status_code == 200
    assert _refresh(user).can_write_console
    e = console_audit.one(AuthEventType.USER_ADMIN_PANEL_ACCESS_CHANGED)
    assert e.metadata["old_permission"] == "read"
    assert e.metadata["new_permission"] == "write"

    assert console_client.put(url, json={"permission": "admin"}).status_code == 400
    assert console_client.put(url, json={}).status_code == 400

    console_audit.events.clear()
    assert console_client.delete(url).status_code == 204
    assert not _refresh(user).console_permission
    e = console_audit.one(AuthEventType.USER_ADMIN_PANEL_ACCESS_CHANGED)
    assert e.metadata["old_permission"] == "write"
    assert e.metadata["new_permission"] is None
    assert console_client.delete(url).status_code == 404


def test_set_console_permission_checks(console_client, console_app, monkeypatch):
    user = add_user("alice", "tests")
    url = f"/console/users/{user.username}/console-permission"
    # inactive user
    user.active = False
    db.session.commit()
    assert console_client.put(url, json={"permission": "read"}).status_code == 400
    user.active = True
    db.session.commit()
    # own permission
    own_url = f"/console/users/{DEFAULT_USER[0]}/console-permission"
    assert console_client.put(own_url, json={"permission": "read"}).status_code == 400
    assert console_client.delete(own_url).status_code == 400
    assert (
        console_client.put(
            "/console/users/unknown/console-permission", json={"permission": "read"}
        ).status_code
        == 404
    )
    # disabled on server
    monkeypatch.setitem(console_app.config, "ENABLE_SUPERADMIN_ASSIGNMENT", False)
    assert console_client.put(url, json={"permission": "read"}).status_code == 403
    assert (
        console_client.get("/console/config").json["enable_superadmin_assignment"]
        is False
    )


def test_change_other_writer(console_client):
    """Console writer can downgrade or remove another writer, the signed-in writer always remains"""
    writer = add_user("writer", "writer", console_permission="write")
    url = f"/console/users/{writer.username}/console-permission"
    assert console_client.put(url, json={"permission": "read"}).status_code == 200
    assert ConsolePermission.write_users_count() == 1
    assert console_client.delete(url).status_code == 204
    assert ConsolePermission.write_users_count() == 1


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------


def test_server_usage(console_client, client):
    workspace = create_workspace()
    init_project = Project.query.filter_by(workspace_id=workspace.id).first()
    user = add_user()
    admin = User.query.filter_by(username="mergin").first()
    project = create_project("project", workspace, admin)
    project.set_role(user.id, ProjectRole.READER)
    db.session.commit()
    upload_file_to_project(project, "test.txt", client)
    resp = console_client.get("/console/usage")
    assert resp.status_code == 200
    assert resp.json["users"] == 2
    assert resp.json["workspaces"] == 1
    assert resp.json["projects"] == 2
    assert resp.json["storage"] == project.disk_usage + init_project.disk_usage
    assert resp.json["active_monthly_contributors"] == 1
    assert resp.json["editors"] == 1
    project.set_role(user.id, ProjectRole.EDITOR)
    db.session.commit()
    assert console_client.get("/console/usage").json["editors"] == 2
    user.inactivate()
    user.anonymize()
    project.delete()
    resp = console_client.get("/console/usage")
    assert resp.json["editors"] == 1
    assert resp.json["users"] == 1
    assert resp.json["projects"] == 1


def test_download_report(app, console_client, monkeypatch):
    url = "/console/reports"
    assert console_client.get(url).status_code == 400
    # bad date format
    resp = console_client.get(f"{url}?date_from=2021-01-01T00:00:00&date_to=2021-01-01")
    assert resp.status_code == 400

    monkeypatch.setitem(app.config, "CONTACT_EMAIL", "test@example.com")
    save_statistics.s().apply()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    resp = console_client.get(f"{url}?date_from=2021-01-01&date_to={today}")
    assert resp.status_code == 200
    assert resp.mimetype == "text/csv"
    lines = resp.data.splitlines()
    assert len(lines) == 2
    stat = MerginStatistics.query.first()
    keys = list(asdict(ServerCallhomeData(**stat.data)).keys()) + ["created_at"]
    assert lines[0].decode("UTF-8") == ",".join(keys)

    # empty response
    stat.created_at = datetime(2020, 1, 1, tzinfo=timezone.utc)
    db.session.commit()
    resp = console_client.get(f"{url}?date_from=2021-01-01&date_to={today}")
    assert len(resp.data.splitlines()) == 1


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


def test_list_projects(console_client):
    user = User.query.filter_by(username="mergin").first()
    # there is already default project
    resp = console_client.get("/console/projects?page=1&per_page=10")
    assert resp.status_code == 200
    assert resp.json["count"] == 1
    # mark as inactive
    p = db.session.get(Project, resp.json["items"][0]["id"])
    p.removed_at = datetime.utcnow()
    p.removed_by = user.id
    db.session.commit()
    test_workspace = create_workspace()
    for i in range(14):
        create_project("foo" + str(i), test_workspace, user)

    url = "/console/projects?page=1&per_page=10&order_params=name ASC"
    resp = console_client.get(url)
    assert resp.json["count"] == 15
    projects = resp.json["items"]
    assert len(projects) == 10
    assert "foo5" in projects[9]["name"]
    assert "v0" == projects[9]["version"]

    resp = console_client.get(
        "/console/projects?page=1&per_page=10&order_params=removed_at ASC"
    )
    assert resp.json["items"][0]["name"] == p.name
    assert resp.json["items"][0]["removed_by"] == "mergin"
    resp = console_client.get(
        "/console/projects?page=1&per_page=15&order_params=created DESC"
    )
    assert resp.json["items"][0]["name"] == "foo13"
    resp = console_client.get("/console/projects?page=1&per_page=15&like=12")
    assert [i["name"] for i in resp.json["items"]] == ["foo12"]
    resp = console_client.get("/console/projects?page=1&per_page=15&like=invalid")
    assert len(resp.json["items"]) == 0
    resp = console_client.get("/console/projects?page=1&per_page=15&like=mergin")
    assert len(resp.json["items"]) == 15
    # delete project permanently
    p.delete()
    resp = console_client.get("/console/projects?page=1&per_page=15&like=mergin")
    assert len(resp.json["items"]) == 14


def test_get_project(client, console_client):
    project = Project.query.filter_by(
        workspace_id=test_workspace_id, name=test_project
    ).first()
    resp = console_client.get(f"/console/projects/{project.id}")
    assert resp.status_code == 200
    assert resp.json["id"] == str(project.id)
    assert resp.json["name"] == test_project
    assert resp.json["workspace"] == project.workspace.name
    assert resp.json["public"] == project.public
    assert not resp.json["removed_at"]

    # project marked for removal is still available in console
    client.post(f"/v2/projects/{project.id}/scheduleDelete")
    resp = console_client.get(f"/console/projects/{project.id}")
    assert resp.status_code == 200
    assert resp.json["removed_at"]
    assert resp.json["removed_by"] == DEFAULT_USER[0]

    # permanently deleted project is gone
    console_client.delete(f"/console/projects/{project.id}")
    assert console_client.get(f"/console/projects/{project.id}").status_code == 404
    assert console_client.get("/console/projects/invalid").status_code == 404
    resp = console_client.get("/console/projects/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


def test_restore_project(client, console_client, console_audit, diff_project):
    """Test project deleted by user and restored in console"""
    project_dir = diff_project.storage.project_dir
    client.delete(f"/v1/project/{diff_project.workspace.name}/{diff_project.name}")
    resp = console_client.get("/console/projects?page=1&per_page=10")
    assert resp.json["count"] == 1
    assert resp.json["items"][0]["removed_at"]

    resp = console_client.post(f"/console/projects/{diff_project.id}/restore")
    assert resp.status_code == 201
    db.session.expire_all()
    project = db.session.get(Project, diff_project.id)
    assert not project.removed_at
    assert not project.removed_by
    assert os.path.exists(project_dir)
    assert (
        console_audit.one(SyncEventType.PROJECT_RESTORED).target_project_id
        == project.id
    )
    # restoring active project is no-op
    resp = console_client.post(f"/console/projects/{diff_project.id}/restore")
    assert resp.status_code == 201
    resp = console_client.post(
        "/console/projects/00000000-0000-0000-0000-000000000000/restore"
    )
    assert resp.status_code == 404
    assert console_client.post("/console/projects/invalid/restore").status_code == 404


def test_delete_project(client, console_client):
    project = Project.query.filter_by(
        workspace_id=test_workspace_id, name=test_project
    ).first()
    project_id = project.id
    project_dir = project.storage.project_dir
    # active project is deleted immediately
    assert console_client.delete(f"/console/projects/{project_id}").status_code == 204
    db.session.expire_all()
    project = db.session.get(Project, project_id)
    assert project.storage_params is None and project.removed_at
    assert (
        project.removed_by == User.query.filter_by(username=DEFAULT_USER[0]).first().id
    )
    assert not os.path.exists(project_dir)
    assert console_client.delete(f"/console/projects/{project_id}").status_code == 404
    assert console_client.delete("/console/projects/invalid").status_code == 404

    # project marked for removal by user
    owner = add_user("owner", "owner")
    project = create_project("removed", create_workspace(), owner)
    project_id = project.id
    assert client.post(f"/v2/projects/{project_id}/scheduleDelete").status_code == 204
    assert console_client.delete(f"/console/projects/{project_id}").status_code == 204


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def test_console_cli(runner, audit_capture):
    add_user("alice", "alice")
    result = runner.invoke(args=["console", "add", "alice", "--permission", "read"])
    assert result.exit_code == 0, result.output
    user = User.query.filter_by(username="alice").first()
    assert user.console_permission_level == "read"
    e = audit_capture.one(AuthEventType.USER_ADMIN_PANEL_ACCESS_CHANGED)
    assert e.metadata["source"] == "cli"
    assert e.actor_id is None
    assert e.metadata["new_permission"] == "read"

    # already has permission
    result = runner.invoke(args=["console", "add", "alice", "--permission", "write"])
    assert result.exit_code == 1
    # unknown user and invalid permission
    result = runner.invoke(args=["console", "add", "bob", "--permission", "write"])
    assert result.exit_code == 1
    result = runner.invoke(args=["console", "add", "alice", "--permission", "admin"])
    assert result.exit_code == 2

    result = runner.invoke(
        args=["console", "update", "alice@mergin.com", "--permission", "write"]
    )
    assert result.exit_code == 0, result.output
    db.session.expire_all()
    assert user.can_write_console

    result = runner.invoke(args=["console", "list"])
    assert result.exit_code == 0
    assert "alice\talice@mergin.com\twrite" in result.output
    assert f"{DEFAULT_USER[0]}\t" in result.output

    result = runner.invoke(args=["console", "remove", "alice"])
    assert result.exit_code == 0, result.output
    db.session.expire_all()
    assert not user.console_permission
    result = runner.invoke(args=["console", "remove", "alice"])
    assert result.exit_code == 1


def test_console_cli_last_writer(runner):
    result = runner.invoke(
        args=["console", "update", DEFAULT_USER[0], "--permission", "read"]
    )
    assert result.exit_code == 1
    result = runner.invoke(args=["console", "remove", DEFAULT_USER[0]])
    assert result.exit_code == 1
    result = runner.invoke(args=["console", "remove", DEFAULT_USER[0], "--force"])
    assert result.exit_code == 0
    db.session.expire_all()
    assert ConsolePermission.write_users_count() == 0


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------


def test_main_app_admin_routes_removed(client):
    """Admin endpoints are served only by console app"""
    assert client.get("/app/admin/users?page=1&per_page=10").status_code == 404
    assert client.get("/app/admin/projects?page=1&per_page=10").status_code == 404
    assert client.get("/app/admin/usage").status_code == 404
    assert client.get("/app/admin/report").status_code == 404
    assert client.post("/app/admin/login", json={}).status_code in (404, 405)
    assert client.get("/console/profile").status_code == 404


def test_main_app_startup_data(app, client):
    """Main app tells only whether user has read access to everything, not console permission"""
    resp = client.get("/app/init")
    assert resp.json["app_read"] is True
    assert "superuser" not in resp.json and "console_access" not in resp.json
    assert client.get("/v1/user/profile").json["app_read"] is True
    add_user("reader", "reader", console_permission="read")
    add_user("user", "user")
    login(client, "reader", "reader")
    assert client.get("/app/init").json["app_read"] is True
    login(client, "user", "user")
    assert client.get("/app/init").json["app_read"] is False
    assert client.get("/v1/user/profile").json["app_read"] is False
    client.get("/app/auth/logout")
    assert client.get("/app/init").json["app_read"] is False


def test_main_app_console_reader(app, client):
    """Console reader has read only access to projects in main app"""
    add_user("reader", "reader", console_permission="read")
    owner = add_user("owner", "owner")
    project = create_project("private", create_workspace(), owner)
    project.set_role(owner.id, ProjectRole.OWNER)
    db.session.commit()
    login(client, "reader", "reader")
    assert client.get(f"/v2/projects/{project.id}").status_code == 200
    resp = client.patch(f"/v2/projects/{project.id}", json={"name": "renamed"})
    assert resp.status_code == 403
    assert client.get(f"/v2/projects/{project.id}/collaborators").status_code == 403
    assert client.delete(f"/v2/projects/{project.id}").status_code == 403
    # cannot create projects or users
    resp = client.post(f"/v1/project/{project.workspace.name}", json={"name": "new"})
    assert resp.status_code == 403
    data = {
        "email": "new@mergin.com",
        "password": "#pwd1234",
        "role": "reader",
        "workspace_id": test_workspace_id,
    }
    assert client.post("/v2/users", json=data).status_code == 403


def test_main_app_console_writer(app, client):
    """In CE console writer is admin of global workspace (can manage projects and users)"""
    owner = add_user("owner", "owner")
    project = create_project("private", create_workspace(), owner)
    project.set_role(owner.id, ProjectRole.OWNER)
    db.session.commit()
    assert client.get(f"/v2/projects/{project.id}/collaborators").status_code == 200
    resp = client.post(f"/v1/project/{project.workspace.name}", json={"name": "new"})
    assert resp.status_code == 200
    data = {
        "email": "new@mergin.com",
        "password": "#pwd1234",
        "role": "reader",
        "workspace_id": test_workspace_id,
    }
    assert client.post("/v2/users", json=data).status_code == 201
    # only workspace owner (which console writer is not) can create another owner
    data = {**data, "email": "owner2@mergin.com", "role": "owner"}
    assert client.post("/v2/users", json=data).status_code == 403
