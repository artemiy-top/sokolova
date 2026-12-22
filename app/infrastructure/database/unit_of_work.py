from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.infrastructure.repositories.rate import SqlRateRepository
from app.infrastructure.repositories.subscription import SqlSubscriptionRepository
from app.infrastructure.repositories.user import SqlUserRepository


class SqlAlchemyUnitOfWork(IUnitOfWork):
    def __init__(self, sessions: async_sessionmaker[AsyncSession]):
        self.sessions = sessions

    async def __aenter__(self) -> Self:
        self.session = self.sessions()
        self.users = SqlUserRepository(self.session)
        self.subscriptions = SqlSubscriptionRepository(self.session)
        self.rates = SqlRateRepository(self.session)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is None:
                try:
                    await self.commit()
                except BaseException:
                    await self.rollback()
                    raise
            else:
                await self.rollback()
        finally:
            await self.session.close()

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()
