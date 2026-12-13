"""Normalized identifiers

Revision ID: 004_normalized_identifiers
Revises: 003_platform_admin
Create Date: 2026-12-13

"""

import sqlalchemy as sa
from alembic import op

revision = "004_normalized_identifiers"
down_revision = "003_platform_admin"
branch_labels = None
depends_on = None


def _assert_no_duplicates(column: str, table: str) -> None:
    duplicates = (
        op.get_bind()
        .execute(
            sa.text(
                f"SELECT lower({column}), count(*) FROM {table} "
                f"GROUP BY lower({column}) HAVING count(*) > 1"
            )
        )
        .fetchall()
    )
    if duplicates:
        raise RuntimeError(
            f"Case-insensitive Duplikate in {table}.{column}: {duplicates}. "
            "Bitte vor der Migration auflösen."
        )


def upgrade():
    _assert_no_duplicates("username", "mqtt_accounts")
    op.add_column("mqtt_accounts", sa.Column("username_normalized", sa.String(100)))
    op.execute("UPDATE mqtt_accounts SET username_normalized = lower(username)")
    op.create_index(
        "ix_mqtt_accounts_username_normalized",
        "mqtt_accounts",
        ["username_normalized"],
        unique=True,
    )

    op.add_column("users", sa.Column("handle", sa.String(100)))
    op.add_column("users", sa.Column("handle_normalized", sa.String(100)))
    op.create_index(
        "ix_users_handle_normalized",
        "users",
        ["handle_normalized"],
        unique=True,
    )


def downgrade():
    op.drop_index("ix_users_handle_normalized", table_name="users")
    op.drop_column("users", "handle_normalized")
    op.drop_column("users", "handle")
    op.drop_index(
        "ix_mqtt_accounts_username_normalized",
        table_name="mqtt_accounts",
    )
    op.drop_column("mqtt_accounts", "username_normalized")
