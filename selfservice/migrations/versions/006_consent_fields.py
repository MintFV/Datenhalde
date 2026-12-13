"""Open data consent fields

Revision ID: 006_consent_fields
Revises: 005_device_unique
Create Date: 2026-12-13

"""

import sqlalchemy as sa
from alembic import op

revision = "006_consent_fields"
down_revision = "005_device_unique"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("opendata_consent_at", sa.DateTime()))
    op.add_column("users", sa.Column("opendata_consent_version", sa.String(20)))
    op.add_column("devices", sa.Column("opendata_consent_at", sa.DateTime()))
    op.add_column("devices", sa.Column("opendata_consent_version", sa.String(20)))


def downgrade():
    op.drop_column("devices", "opendata_consent_version")
    op.drop_column("devices", "opendata_consent_at")
    op.drop_column("users", "opendata_consent_version")
    op.drop_column("users", "opendata_consent_at")
