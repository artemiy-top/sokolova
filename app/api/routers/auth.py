from fastapi import APIRouter

from app.api.schemas import Credentials, Profile, Token
from app.core.dependencies import CurrentUser, HasherDep, UOWDep
from app.infrastructure.security import create_token
from app.use_cases.auth import LoginUseCase, ProfileUseCase, RegisterUseCase

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", status_code=201)
async def register(data: Credentials, uow: UOWDep, hasher: HasherDep) -> Token:
    user = await RegisterUseCase(uow, hasher).execute(data.login, data.password)
    return Token(access_token=create_token(user.id))


@router.post("/login")
async def login(data: Credentials, uow: UOWDep, hasher: HasherDep) -> Token:
    user = await LoginUseCase(uow, hasher).execute(data.login, data.password)
    return Token(access_token=create_token(user.id))


@router.get("/me")
async def me(user_id: CurrentUser, uow: UOWDep) -> Profile:
    user = await ProfileUseCase(uow).execute(user_id)
    return Profile(login=user.login, created_at=user.created_at)
