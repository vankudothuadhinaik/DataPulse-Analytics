from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utc_now_naive() -> datetime:
    """Return UTC in the database's timezone-naive timestamp representation."""
    return datetime.now(UTC).replace(tzinfo=None)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_time_name", "occurred_at", "event_name"),
        Index("uq_events_client_event_id", "client_event_id", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_name: Mapped[str] = mapped_column(String(80), index=True)
    user_id: Mapped[str] = mapped_column(String(120), index=True)
    session_id: Mapped[str] = mapped_column(String(120), index=True)
    country: Mapped[str] = mapped_column(
        String(80), default="Unknown", server_default="Unknown", index=True
    )
    device: Mapped[str] = mapped_column(
        String(40), default="desktop", server_default="desktop"
    )
    value: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, index=True)
    client_event_id: Mapped[str | None] = mapped_column(String(64))
    payload_fingerprint: Mapped[str | None] = mapped_column(String(64))
