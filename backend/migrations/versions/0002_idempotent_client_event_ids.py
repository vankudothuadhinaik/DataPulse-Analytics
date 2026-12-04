"""Add optional client event IDs for retry-safe ingestion.

Revision ID: 0002_idempotent_event_ids
Revises: 0001_create_events
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_idempotent_event_ids"
down_revision = "0001_create_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("client_event_id", sa.String(length=64), nullable=True))
    op.add_column("events", sa.Column("payload_fingerprint", sa.String(length=64), nullable=True))
    op.create_index(
        "uq_events_client_event_id", "events", ["client_event_id"], unique=True
    )


def downgrade() -> None:
    op.drop_index("uq_events_client_event_id", table_name="events")
    op.drop_column("events", "payload_fingerprint")
    op.drop_column("events", "client_event_id")
