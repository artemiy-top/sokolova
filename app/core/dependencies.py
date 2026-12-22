from collections.abc import AsyncIterator
from datetime import date, datetime
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.domain.exceptions import InvalidCredentials
from app.domain.interfaces.security import PasswordHasher
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.infrastructure.database.engine import engine
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.security import ScryptHasher, decode_token

sessions = async_sessionmaker(engine)
hasher = ScryptHasher()
bearer = HTTPBearer(auto_error=False)


async def get_uow() -> AsyncIterator[IUnitOfWork]:
    async with SqlAlchemyUnitOfWork(sessions) as uow:
        yield uow


def get_hasher() -> PasswordHasher:
    return hasher


def local_today(
    timezone: Annotated[str, Header(alias="X-Timezone")] = "Europe/Moscow",
) -> date:
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(422, "Неизвестный часовой пояс") from exc
    return datetime.now(zone).date()


def current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UUID:
    """Достаёт id пользователя из заголовка Authorization: Bearer ..."""
    if credentials is None:
        raise HTTPException(401, "Нужен вход в аккаунт")
    try:
        return decode_token(credentials.credentials)
    except InvalidCredentials as exc:
        raise HTTPException(401, "Сессия истекла, войдите снова") from exc


UOWDep = Annotated[IUnitOfWork, Depends(get_uow, scope="function")]
HasherDep = Annotated[PasswordHasher, Depends(get_hasher)]
Today = Annotated[date, Depends(local_today)]
CurrentUser = Annotated[UUID, Depends(current_user_id)]
