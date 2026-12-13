"""Unique device per tenant

Revision ID: 005_device_unique
Revises: 004_normalized_identifiers
Create Date: 2026-12-13

"""

from alembic import op

revision = "005_device_unique"
down_revision = "004_normalized_identifiers"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("devices") as batch_op:
        batch_op.create_unique_constraint(
            "uq_device_tenant_device",
            ["tenant_id", "device_id"],
        )


def downgrade():
    with op.batch_alter_table("devices") as batch_op:
        batch_op.drop_constraint("uq_device_tenant_device", type_="unique")
