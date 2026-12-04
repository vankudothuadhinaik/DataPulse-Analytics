from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


NonBlankEventName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]
NonBlankUserId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
NonBlankSessionId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
NonBlankCountry = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]
NonBlankDevice = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
]
ClientEventId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
]


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_name: NonBlankEventName
    user_id: NonBlankUserId
    session_id: NonBlankSessionId
    country: NonBlankCountry = "Unknown"
    device: NonBlankDevice = "desktop"
    value: float = Field(default=0, ge=0, allow_inf_nan=False)
    occurred_at: datetime | None = None
    client_event_id: ClientEventId | None = None

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at_to_utc_naive(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value
        return value.astimezone(UTC).replace(tzinfo=None)


class Metrics(BaseModel):
    events: int
    users: int
    sessions: int
    value_sum: float
