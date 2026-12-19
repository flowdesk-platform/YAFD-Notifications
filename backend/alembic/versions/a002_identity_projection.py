"""Local identity version and inbox for independent Auth integration."""

import sqlalchemy as sa

from alembic import op

revision = "notifications_identity_002"
down_revision = "08a4833ecb13"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "identity_projection_state",
        sa.Column("user_id", sa.Uuid(), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("disabled", sa.Boolean(), nullable=False),
        sa.Column("deleted", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "processed_identity_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("consumer", sa.String(50), primary_key=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    for table in ["identity_projection_state", "processed_identity_events"]:
        for column in ["updated_at"]:
            op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade():
    op.drop_table("processed_identity_events")
    op.drop_table("identity_projection_state")
