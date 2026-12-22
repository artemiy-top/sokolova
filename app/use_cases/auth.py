import asyncio
import re
from uuid import UUID, uuid4

from app.domain.entities.user import User
from app.domain.exceptions import InvalidCredentials, InvalidInput
from app.domain.interfaces.security import PasswordHasher
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.use_cases.base import BaseUseCase

LOGIN_RE = re.compile(r"[a-z0-9_.-]{3,32}")


def normalize_login(login: str) -> str:
    return login.strip().lower()


class AuthUseCase(BaseUseCase):
    def __init__(self, uow: IUnitOfWork, hasher: PasswordHasher):
        super().__init__(uow)
        self.hasher = hasher


class RegisterUseCase(AuthUseCase):
    async def execute(self, login: str, password: str) -> User:
        login = normalize_login(login)
        if not LOGIN_RE.fullmatch(login):
            raise InvalidInput("Логин: 3–32 символа, латиница, цифры и _ . -")
        if not 8 <= len(password) <= 128:
            raise InvalidInput("Пароль: от 8 до 128 символов")
        # scrypt намеренно медленный: выносим из цикла событий
        password_hash = await asyncio.to_thread(self.hasher.hash, password)
        user = User(uuid4(), login, password_hash)
        await self.uow.users.add(user)
        await self.uow.rates.add_defaults(user.id)
        return user


class LoginUseCase(AuthUseCase):
    async def execute(self, login: str, password: str) -> User:
        user = await self.uow.users.get_by_login(normalize_login(login))
        stored = user.password_hash if user else self.hasher.dummy_hash
        valid = await asyncio.to_thread(self.hasher.verify, password, stored)
        if user is None or not valid:
            raise InvalidCredentials("Неверный логин или пароль")
        return user


class ProfileUseCase(BaseUseCase):
    async def execute(self, user_id: UUID) -> User:
        user = await self.uow.users.get(user_id)
        if user is None:  # аккаунт удалён, а токен ещё действует
            raise InvalidCredentials("Аккаунт не найден, войдите снова")
        return user
