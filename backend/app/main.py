import os
import secrets
import hashlib
import json

from fastapi import Header, HTTPException

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Event
from .schemas import EventIn, Metrics

app = FastAPI(title="DataPulse Analytics API", version="1.0.0")


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Require a configured API key outside local development.

    Set DATAPULSE_API_KEY to protect ingestion and analytics routes. In a
    production environment, refusing requests without a configured key avoids
    accidentally exposing the demo API with authentication disabled.
    """
    expected = os.getenv("DATAPULSE_API_KEY")
    environment = os.getenv("ENVIRONMENT", "development").strip().lower()
    if not expected:
        if environment in {"production", "prod"}:
            raise HTTPException(status_code=503, detail="API authentication is not configured")
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

# Explicit opt-in for the local Compose demo only. Production schema changes
# must be applied by the release migration step (alembic upgrade head).
if os.getenv("DATAPULSE_AUTO_CREATE_TABLES", "").strip().lower() == "true":
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    """Report readiness only when the database dependency can answer a query."""
    try:
        db.execute(select(1))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "dependency": "database"},
        )
    return {"status": "ready"}


@app.post("/events", status_code=201, dependencies=[Depends(require_api_key)])
def ingest(event: EventIn, db: Session = Depends(get_db)) -> dict[str, int]:
    payload = event.model_dump(exclude_none=True)
    fingerprint_payload = event.model_dump(
        mode="json", exclude_none=True, exclude={"client_event_id"}
    )
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    obj = Event(**payload, payload_fingerprint=fingerprint)
    try:
        db.add(obj)
        db.commit()
        db.refresh(obj)
    except IntegrityError as exc:
        db.rollback()
        if event.client_event_id:
            existing = db.scalar(
                select(Event).where(Event.client_event_id == event.client_event_id)
            )
            if existing is not None:
                if secrets.compare_digest(existing.payload_fingerprint or "", fingerprint):
                    return JSONResponse(
                        status_code=200,
                        content={"id": existing.id, "duplicate": True},
                    )
                raise HTTPException(
                    status_code=409,
                    detail="client_event_id was already used for a different event",
                ) from exc
        raise HTTPException(
            status_code=503,
            detail="Event could not be persisted; please retry.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Event could not be persisted; please retry.",
        ) from exc
    return {"id": obj.id}


@app.get("/analytics/metrics", response_model=Metrics, dependencies=[Depends(require_api_key)])
def metrics(db: Session = Depends(get_db)) -> Metrics:
    return Metrics(
        events=db.scalar(select(func.count(Event.id))) or 0,
        users=db.scalar(select(func.count(func.distinct(Event.user_id)))) or 0,
        sessions=db.scalar(select(func.count(func.distinct(Event.session_id)))) or 0,
        value_sum=float(db.scalar(select(func.coalesce(func.sum(Event.value), 0))) or 0),
    )


@app.get("/analytics/top-events", dependencies=[Depends(require_api_key)])
def top_events(db: Session = Depends(get_db)) -> list[dict[str, int | str]]:
    rows = db.execute(
        select(Event.event_name, func.count(Event.id).label("count"))
        .group_by(Event.event_name)
        .order_by(func.count(Event.id).desc(), Event.event_name.asc())
        .limit(10)
    ).all()
    return [{"event": row.event_name, "count": row.count} for row in rows]
