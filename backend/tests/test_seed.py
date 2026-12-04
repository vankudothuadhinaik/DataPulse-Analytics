import random
from datetime import UTC, datetime

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Event
from app.seed import seed_events


def test_seed_events_inserts_unique_ids_into_an_existing_schema():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    now = datetime(2026, 1, 1, tzinfo=UTC).replace(tzinfo=None)

    with Session(engine) as session:
        inserted = seed_events(session, count=4, rng=random.Random(7), now=now)
        assert inserted == 4
        assert session.scalar(select(func.count(Event.id))) == 4
        event_ids = session.scalars(select(Event.client_event_id)).all()
        assert len(set(event_ids)) == 4
        assert all(event_id.startswith("seed-") for event_id in event_ids)
        assert session.scalar(select(func.min(Event.occurred_at))) < now

    engine.dispose()
