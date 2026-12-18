# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

from pathlib import Path

from flask_migrate import downgrade, upgrade
from sqlalchemy import text

from ..app import db
from .utils import (
    make_migration_app,
    make_migration_engine,
    ordered_revisions,
    run_migration_lifecycle,
)

MIGRATIONS_DIR = str(Path(__file__).parents[2] / "migrations")
# 1fcbea2a0f2c (drop_namespace_related_objects) has an intentional no-op downgrade
# because removing namespace tables is irreversible.  We stop there.
DOWNGRADE_TARGET = "1fcbea2a0f2c"

migration_engine = make_migration_engine("mergin_migration_test")
migration_app = make_migration_app(
    model_modules=[
        "mergin.auth.models",
        "mergin.stats.models",
        "mergin.sync.models",
    ]
)


def test_migration_lifecycle(migration_app, migration_engine):
    """Exercise the full migration chain: empty DB → head (one step at a time) → schema check → partial downgrade."""
    run_migration_lifecycle(
        migration_engine,
        MIGRATIONS_DIR,
        ordered_revisions(MIGRATIONS_DIR),
        db.metadata,
        DOWNGRADE_TARGET,
    )


def test_console_permissions_migration(migration_app, migration_engine):
    """Server admins become console writers, downgrade restores is_admin from writers"""
    before, revision = "d8a2f6c1e5b4", "a7c3e9f15b20"
    upgrade(directory=MIGRATIONS_DIR, revision=before)
    with migration_engine.begin() as conn:
        conn.execute(text('DELETE FROM "user"'))
        conn.execute(
            text(
                """
                INSERT INTO "user" (username, email, active, is_admin, verified_email, registration_date, receive_notifications)
                VALUES
                    ('admin', 'admin@example.com', true, true, true, now(), true),
                    ('inactive_admin', 'inactive@example.com', false, true, true, now(), true),
                    ('user', 'user@example.com', true, false, true, now(), true),
                    ('legacy', 'legacy@example.com', true, null, true, now(), true)
                """
            )
        )

    upgrade(directory=MIGRATIONS_DIR, revision=revision)
    with migration_engine.begin() as conn:
        rows = conn.execute(
            text(
                """
                SELECT u.username, cp.permission
                FROM console_permissions cp JOIN "user" u ON u.id = cp.user_id
                ORDER BY u.username
                """
            )
        ).fetchall()
        assert [tuple(r) for r in rows] == [
            ("admin", "write"),
            ("inactive_admin", "write"),
        ]
        # admin flag is no longer used, downgrade restores it from console writers,
        # also for users whose console permission was revoked or granted after upgrade
        conn.execute(
            text(
                """
                DELETE FROM console_permissions
                WHERE user_id = (SELECT id FROM "user" WHERE username = 'inactive_admin')
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO console_permissions (user_id, permission, created_at)
                SELECT id, 'read', now() FROM "user" WHERE username = 'user'
                """
            )
        )

    downgrade(directory=MIGRATIONS_DIR, revision=before)
    with migration_engine.connect() as conn:
        admins = conn.execute(
            text('SELECT username FROM "user" WHERE is_admin ORDER BY username')
        ).fetchall()
        assert [r[0] for r in admins] == ["admin"]
        assert not conn.execute(
            text("SELECT to_regclass('console_permissions')")
        ).scalar()
        assert not conn.execute(
            text("SELECT 1 FROM pg_type WHERE typname = 'console_permission_level'")
        ).scalar()
