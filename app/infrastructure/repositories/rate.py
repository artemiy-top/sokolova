from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.rates import DEFAULT_RATES
from app.domain.exceptions import NotFound
from app.domain.interfaces.repositories import RateRepository
from app.infrastructure.database.models import RateRow


class SqlRateRepository(RateRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_all(self, user_id: UUID) -> dict[str, Decimal]:
        rows = await self.session.execute(
            select(RateRow.code, RateRow.rate).where(RateRow.user_id == user_id)
        )
        return {code: rate for code, rate in rows}

    async def add_defaults(self, user_id: UUID) -> None:
        self.session.add_all(
            RateRow(user_id=user_id, code=code, rate=rate)
            for code, rate in DEFAULT_RATES.items()
        )
        await self.session.flush()

    async def set(self, user_id: UUID, code: str, rate: Decimal) -> None:
        result = await self.session.execute(
            update(RateRow)
            .where(RateRow.user_id == user_id, RateRow.code == code)
            .values(rate=rate)
        )
        if result.rowcount == 0:
            raise NotFound("Валюта не найдена")
