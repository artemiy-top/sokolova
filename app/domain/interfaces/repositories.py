from abc import ABC, abstractmethod
from decimal import Decimal
from uuid import UUID

from app.domain.entities.subscription import Subscription
from app.domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def get_by_login(self, login: str) -> User | None: ...

    @abstractmethod
    async def get(self, user_id: UUID) -> User | None: ...


class SubscriptionRepository(ABC):
    @abstractmethod
    async def add(self, sub: Subscription) -> None: ...

    @abstractmethod
    async def get(self, sub_id: UUID, user_id: UUID) -> Subscription: ...

    @abstractmethod
    async def list_all(self, user_id: UUID) -> list[Subscription]: ...

    @abstractmethod
    async def update(self, sub: Subscription) -> None: ...

    @abstractmethod
    async def delete(self, sub_id: UUID, user_id: UUID) -> None: ...


class RateRepository(ABC):
    @abstractmethod
    async def get_all(self, user_id: UUID) -> dict[str, Decimal]: ...

    @abstractmethod
    async def add_defaults(self, user_id: UUID) -> None: ...

    @abstractmethod
    async def set(self, user_id: UUID, code: str, rate: Decimal) -> None: ...
