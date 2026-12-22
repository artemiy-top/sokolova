from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    InvalidCredentials,
    InvalidInput,
    NotFound,
    UserAlreadyExists,
)

STATUS = {
    InvalidInput: 422,
    NotFound: 404,
    UserAlreadyExists: 409,
    InvalidCredentials: 401,
}


def register_handlers(app: FastAPI) -> None:
    def make(code: int):
        async def handle(request: Request, exc: Exception):
            return JSONResponse({"detail": str(exc)}, status_code=code)

        return handle

    for exc_type, code in STATUS.items():
        app.add_exception_handler(exc_type, make(code))
