"""Platform admin flag

Revision ID: 003_platform_admin
Revises: 002_tenant_memberships
Create Date: 2026-12-13

"""

import sqlalchemy as sa
from alembic import op

revision = "003_platform_admin"
down_revision = "002_tenant_memberships"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column(
            "is_platform_admin",
            sa.Boolean(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade():
    op.drop_column("users", "is_platform_admin")
