"""Add console_permissions table and migrate admins to console writers

Revision ID: a7c3e9f15b20
Revises: d8a2f6c1e5b4
Create Date: 2026-12-07 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a7c3e9f15b20"
down_revision = "d8a2f6c1e5b4"
branch_labels = None
depends_on = None


def upgrade():
    console_permission_level = sa.Enum("read", "write", name="console_permission_level")
    op.create_table(
        "console_permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("permission", console_permission_level, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("fk_console_permissions_user_id_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_console_permissions")),
    )
    op.create_index(
        op.f("ix_console_permissions_user_id"),
        "console_permissions",
        ["user_id"],
        unique=True,
    )
    # all current server admins become console writers
    op.execute(
        """
        INSERT INTO console_permissions (user_id, permission, created_at)
        SELECT id, 'write', now() FROM "user" WHERE is_admin IS TRUE;
        """
    )


def downgrade():
    op.execute(
        """
        UPDATE "user" SET is_admin = (
            id IN (SELECT user_id FROM console_permissions WHERE permission = 'write')
        );
        """
    )
    op.drop_index(
        op.f("ix_console_permissions_user_id"), table_name="console_permissions"
    )
    op.drop_table("console_permissions")
    sa.Enum(name="console_permission_level").drop(op.get_bind(), checkfirst=False)
