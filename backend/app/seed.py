"""Generate deterministic-shape demo events in an already migrated database."""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy.orm import Session

from .db import SessionLocal
from .models import Event, utc_now_naive

EVENT_NAMES = ("page_view", "signup", "login", "purchase", "add_to_cart")
COUNTRIES = ("India", "United Kingdom", "United States", "Germany", "Singapore")
DEVICES = ("desktop", "mobile", "tablet")


def seed_events(
    session: Session,
    *,
    count: int = 10_000,
    rng: random.Random | None = None,
    now: datetime | None = None,
) -> int:
    """Insert sample analytics rows without creating or altering the schema."""
    if count < 0:
        raise ValueError("count must be non-negative")
    source = rng or random.Random()
    current_time = now or utc_now_naive()
    try:
        for _ in range(count):
            session.add(
                Event(
                    event_name=source.choice(EVENT_NAMES),
                    user_id=f"user_{source.randint(1, 2500)}",
                    session_id=f"session_{source.randint(1, 5000)}",
                    country=source.choice(COUNTRIES),
                    device=source.choice(DEVICES),
                    value=round(source.uniform(5, 250), 2) if source.random() < 0.12 else 0,
                    occurred_at=current_time - timedelta(minutes=source.randint(0, 43_200)),
                    client_event_id=f"seed-{uuid4().hex}",
                )
            )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=10_000, help="number of sample rows")
    args = parser.parse_args()
    with SessionLocal() as session:
        seeded = seed_events(session, count=args.count)
    print(f"Inserted {seeded:,} demo events")


if __name__ == "__main__":
    main()
