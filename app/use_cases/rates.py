from decimal import Decimal
from uuid import UUID

from app.domain.entities.rates import BASE_CURRENCY
from app.domain.exceptions import InvalidInput
from app.use_cases.base import BaseUseCase


class GetRates(BaseUseCase):
    async def execute(self, user_id: UUID) -> dict[str, Decimal]:
        return await self.uow.rates.get_all(user_id)


class SetRate(BaseUseCase):
    async def execute(
        self, user_id: UUID, code: str, rate: Decimal
    ) -> dict[str, Decimal]:
        code = code.strip().upper()
        if code == BASE_CURRENCY:
            raise InvalidInput("Курс рубля всегда равен 1")
        if not Decimal(0) < rate <= Decimal(1_000_000):
            raise InvalidInput("Курс должен быть больше нуля")
        await self.uow.rates.set(user_id, code, rate.quantize(Decimal("0.0001")))
        return await self.uow.rates.get_all(user_id)
