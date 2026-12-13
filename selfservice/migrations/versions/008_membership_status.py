"""Membership status

Revision ID: 008_membership_status
Revises: 007_tenant_settings
Create Date: 2026-12-13

"""

import sqlalchemy as sa
from alembic import op

revision = "008_membership_status"
down_revision = "007_tenant_settings"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tenant_memberships",
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="approved",
        ),
    )


def downgrade():
    op.drop_column("tenant_memberships", "status")
