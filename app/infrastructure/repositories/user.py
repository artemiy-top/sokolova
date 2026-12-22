from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User
from app.domain.exceptions import UserAlreadyExists
from app.domain.interfaces.repositories import UserRepository
from app.infrastructure.database.models import UserRow


def to_domain(row: UserRow) -> User:
    return User(row.id, row.login, row.password_hash, row.created_at)


class SqlUserRepository(UserRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, user: User) -> None:
        self.session.add(
            UserRow(id=user.id, login=user.login, password_hash=user.password_hash)
        )
        try:
            await self.session.flush()
        except IntegrityError as exc:  # нарушена уникальность логина
            raise UserAlreadyExists("Такой логин уже занят") from exc

    async def get_by_login(self, login: str) -> User | None:
        row = await self.session.scalar(select(UserRow).where(UserRow.login == login))
        return to_domain(row) if row else None

    async def get(self, user_id: UUID) -> User | None:
        row = await self.session.get(UserRow, user_id)
        return to_domain(row) if row else None
