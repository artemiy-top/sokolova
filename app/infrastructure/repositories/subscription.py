from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.subscription import Subscription
from app.domain.exceptions import NotFound
from app.domain.interfaces.repositories import SubscriptionRepository
from app.infrastructure.database.models import SubscriptionRow


def to_domain(row: SubscriptionRow) -> Subscription:
    return Subscription(
        row.id, row.user_id, row.name, row.amount, row.currency,
        row.period_months, row.start_date, row.last_day, row.remind_days,
        row.category,
    )


def to_values(sub: Subscription) -> dict:
    return dict(
        name=sub.name, amount=sub.amount, currency=sub.currency,
        period_months=sub.period_months, start_date=sub.start,
        last_day=sub.last_day, remind_days=sub.remind_days,
        category=sub.category,
    )


class SqlSubscriptionRepository(SubscriptionRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, sub: Subscription) -> None:
        self.session.add(SubscriptionRow(id=sub.id, user_id=sub.user_id, **to_values(sub)))
        await self.session.flush()

    async def get(self, sub_id: UUID, user_id: UUID) -> Subscription:
        row = await self.session.scalar(
            select(SubscriptionRow).where(
                SubscriptionRow.id == sub_id, SubscriptionRow.user_id == user_id
            )
        )
        if row is None:
            raise NotFound("Подписка не найдена")
        return to_domain(row)

    async def list_all(self, user_id: UUID) -> list[Subscription]:
        rows = await self.session.scalars(
            select(SubscriptionRow)
            .where(SubscriptionRow.user_id == user_id)
            .order_by(SubscriptionRow.name)
        )
        return [to_domain(row) for row in rows]

    async def update(self, sub: Subscription) -> None:
        result = await self.session.execute(
            update(SubscriptionRow)
            .where(SubscriptionRow.id == sub.id, SubscriptionRow.user_id == sub.user_id)
            .values(**to_values(sub))
        )
        if result.rowcount == 0:
            raise NotFound("Подписка не найдена")

    async def delete(self, sub_id: UUID, user_id: UUID) -> None:
        result = await self.session.execute(
            delete(SubscriptionRow).where(
                SubscriptionRow.id == sub_id, SubscriptionRow.user_id == user_id
            )
        )
        if result.rowcount == 0:
            raise NotFound("Подписка не найдена")
