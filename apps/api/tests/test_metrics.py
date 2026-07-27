from datetime import UTC, datetime, timedelta
from decimal import Decimal

from meterboard.metrics import Meter, Provenance, calculate_runway, risk_for

NOW = datetime(2026, 7, 26, 12, tzinfo=UTC)


def test_runway_uses_remaining_value_and_daily_burn():
    meter = Meter(
        key="credits",
        label="Credits",
        unit="USD",
        used=Decimal("70"),
        remaining=Decimal("30"),
        limit=Decimal("100"),
        period_started_at=NOW - timedelta(days=7),
        resets_at=NOW + timedelta(days=12),
        provenance=Provenance.provider,
    )

    assert calculate_runway(meter, NOW) == Decimal("3.00")
    assert risk_for(meter, NOW) == "at_risk"


def test_no_runway_is_invented_without_remaining_or_period():
    meter = Meter(
        key="cost",
        label="Cost",
        unit="USD",
        used=Decimal("70"),
        provenance=Provenance.provider,
    )

    assert calculate_runway(meter, NOW) is None
    assert risk_for(meter, NOW) == "unknown"


def test_exhausted_meter_is_a_limit_reached():
    meter = Meter(
        key="emails",
        label="Emails",
        unit="emails",
        used=Decimal("1000"),
        remaining=Decimal("0"),
        limit=Decimal("1000"),
        period_started_at=NOW - timedelta(days=10),
        resets_at=NOW + timedelta(days=20),
        provenance=Provenance.provider,
    )

    assert calculate_runway(meter, NOW) == Decimal("0")
    assert risk_for(meter, NOW) == "limit_reached"
