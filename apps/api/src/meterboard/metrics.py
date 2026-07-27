from __future__ import annotations

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Provenance(StrEnum):
    provider = "provider"
    calculated = "calculated"
    manual = "manual"
    invoice = "invoice"


class Meter(BaseModel):
    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    unit: str
    used: Decimal | None = None
    remaining: Decimal | None = None
    limit: Decimal | None = None
    period_started_at: datetime | None = None
    resets_at: datetime | None = None
    provenance: Provenance
    source_label: str | None = None


Risk = Literal["healthy", "at_risk", "limit_reached", "unknown"]


def calculate_runway(meter: Meter, now: datetime) -> Decimal | None:
    if meter.remaining is None:
        return None
    if meter.remaining <= 0:
        return Decimal("0")
    if meter.used is None or meter.used <= 0 or meter.period_started_at is None:
        return None
    elapsed_seconds = Decimal(str((now - meter.period_started_at).total_seconds()))
    if elapsed_seconds <= 0:
        return None
    elapsed_days = elapsed_seconds / Decimal("86400")
    daily_burn = meter.used / elapsed_days
    return (meter.remaining / daily_burn).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def risk_for(meter: Meter, now: datetime) -> Risk:
    runway = calculate_runway(meter, now)
    if runway is None:
        return "unknown"
    if runway == 0:
        return "limit_reached"
    if meter.resets_at is None:
        return "unknown"
    days_to_reset = Decimal(str((meter.resets_at - now).total_seconds())) / Decimal(
        "86400"
    )
    return "at_risk" if runway < days_to_reset else "healthy"
