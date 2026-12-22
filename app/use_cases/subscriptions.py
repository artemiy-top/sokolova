from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

from app.domain.entities.subscription import DEFAULT_CATEGORY, Subscription
from app.domain.exceptions import InvalidInput
from app.use_cases.base import BaseUseCase


@dataclass(frozen=True)
class SubscriptionData:
    name: str
    amount: Decimal
    currency: str
    period_months: int
    start: date
    last_day: bool
    remind_days: int
    category: str | None = None  # None: не менять


class _WriteUseCase(BaseUseCase):
    async def build(
        self, sub_id: UUID, user_id: UUID, d: SubscriptionData, category: str
    ):
        currency = d.currency.strip().upper()
        if currency not in await self.uow.rates.get_all(user_id):
            raise InvalidInput("Неизвестная валюта")
        return Subscription(
            sub_id, user_id, d.name.strip(), d.amount, currency,
            d.period_months, d.start, d.last_day, d.remind_days,
            category,
        )


class CreateSubscription(_WriteUseCase):
    async def execute(self, user_id: UUID, data: SubscriptionData) -> Subscription:
        sub = await self.build(
            uuid4(), user_id, data, data.category or DEFAULT_CATEGORY
        )
        await self.uow.subscriptions.add(sub)
        return sub


class UpdateSubscription(_WriteUseCase):
    async def execute(
        self, user_id: UUID, sub_id: UUID, data: SubscriptionData
    ) -> Subscription:
        old = await self.uow.subscriptions.get(sub_id, user_id)  # 404 для чужой записи
        sub = await self.build(sub_id, user_id, data, data.category or old.category)
        await self.uow.subscriptions.update(sub)
        return sub


class DeleteSubscription(BaseUseCase):
    async def execute(self, user_id: UUID, sub_id: UUID) -> None:
        await self.uow.subscriptions.delete(sub_id, user_id)


class ListSubscriptions(BaseUseCase):
    async def execute(self, user_id: UUID) -> list[Subscription]:
        return await self.uow.subscriptions.list_all(user_id)
