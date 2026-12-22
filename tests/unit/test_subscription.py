from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.entities.subscription import Subscription
from app.domain.exceptions import InvalidInput


def make(**changes) -> Subscription:
    fields = dict(
        id=uuid4(), user_id=uuid4(), name="Музыка", amount=Decimal("199"),
        currency="RUB", period_months=1, start=date(2026, 12, 1),
    )
    return Subscription(**{**fields, **changes})


def test_valid():
    assert make().next_charge(date(2026, 12, 14)) == date(2027, 1, 1)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  "},
        {"amount": Decimal("0")},
        {"amount": Decimal("1.005")},
        {"currency": "usd"},
        {"period_months": 2},
        {"remind_days": 31},
        {"start": date(1999, 1, 1)},
    ],
)
def test_invalid(changes):
    with pytest.raises(InvalidInput):
        make(**changes)
