from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domain.entities.subscription import Subscription


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Profile(BaseModel):
    login: str
    created_at: datetime


class SubscriptionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    amount: Decimal
    currency: str
    period_months: int
    start: date
    last_day: bool = False
    remind_days: int = 3
    category: str | None = None


class SubscriptionOut(BaseModel):
    id: UUID
    name: str
    amount: Decimal
    currency: str
    period_months: int
    start: date
    last_day: bool
    remind_days: int
    next_charge: date
    category: str

    @classmethod
    def from_domain(cls, sub: Subscription, today: date) -> "SubscriptionOut":
        return cls(
            id=sub.id, name=sub.name, amount=sub.amount, currency=sub.currency,
            period_months=sub.period_months, start=sub.start,
            last_day=sub.last_day, remind_days=sub.remind_days,
            next_charge=sub.next_charge(today), category=sub.category,
        )


class RateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rate: Decimal


class EventOut(BaseModel):
    charged_on: date
    subscription: SubscriptionOut


class ForecastMonth(BaseModel):
    month: str  # ГГГГ-ММ
    total_rub: Decimal


class Forecast(BaseModel):
    months: list[ForecastMonth]
    total_rub: Decimal
