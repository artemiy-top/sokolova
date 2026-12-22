"""Календарь списаний, прогноз на год и напоминания."""
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from app.domain.entities.subscription import Subscription
from app.domain.exceptions import InvalidInput
from app.domain.services.calendar import month_bounds
from app.use_cases.base import BaseUseCase

CENT = Decimal("0.01")
MAX_SPAN_DAYS = 400


async def _events(uow, user_id: UUID, begin: date, end: date):
    subs = await uow.subscriptions.list_all(user_id)
    found = [(d, s) for s in subs for d in s.charges(begin, end)]
    return sorted(found, key=lambda pair: (pair[0], pair[1].name))


class EventsUseCase(BaseUseCase):
    async def execute(
        self, user_id: UUID, begin: date, end: date
    ) -> list[tuple[date, Subscription]]:
        if end < begin or (end - begin).days > MAX_SPAN_DAYS:
            raise InvalidInput("Период: от 0 до 400 дней, конец не раньше начала")
        return await _events(self.uow, user_id, begin, end)


class ForecastUseCase(BaseUseCase):
    async def execute(
        self, user_id: UUID, today: date
    ) -> list[tuple[date, Decimal]]:
        """Расходы по 12 календарным месяцам начиная с текущего (в рублях)."""
        rates = await self.uow.rates.get_all(user_id)
        subs = await self.uow.subscriptions.list_all(user_id)
        rows = []
        for offset in range(12):
            first, last = month_bounds(today, offset)
            total = sum(
                (s.amount * rates[s.currency] for s in subs for _ in s.charges(first, last)),
                Decimal(0),
            )
            rows.append((first, total.quantize(CENT)))
        return rows


class RemindersUseCase(BaseUseCase):
    async def execute(
        self, user_id: UUID, today: date
    ) -> list[tuple[date, Subscription]]:
        soon = await _events(self.uow, user_id, today, today + timedelta(days=30))
        return [(d, s) for d, s in soon if (d - today).days <= s.remind_days]
