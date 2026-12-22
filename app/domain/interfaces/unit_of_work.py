from abc import ABC, abstractmethod
from typing import Self

from app.domain.interfaces.repositories import (
    RateRepository,
    SubscriptionRepository,
    UserRepository,
)


class IUnitOfWork(ABC):
    users: UserRepository
    subscriptions: SubscriptionRepository
    rates: RateRepository

    @abstractmethod
    async def __aenter__(self) -> Self: ...

    @abstractmethod
    async def __aexit__(self, exc_type, exc, tb) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
