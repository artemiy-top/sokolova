from fastapi import APIRouter, Response, status

from app.infrastructure.database.engine import check_database

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health(response: Response) -> dict:
    if await check_database():
        return {"status": "ok", "db": {"status": "connected"}}

    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "error", "db": {"status": "disconnected"}}
