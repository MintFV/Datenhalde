"""Tenant settings

Revision ID: 007_tenant_settings
Revises: 006_consent_fields
Create Date: 2026-12-13

"""

import sqlalchemy as sa
from alembic import op

revision = "007_tenant_settings"
down_revision = "006_consent_fields"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "tenants",
        sa.Column(
            "members_can_manage_devices",
            sa.Boolean(),
            nullable=False,
            server_default="1",
        ),
    )


def downgrade():
    op.drop_column("tenants", "members_can_manage_devices")
