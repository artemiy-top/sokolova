from datetime import date
from decimal import Decimal

from fastapi import APIRouter

from app.api.schemas import EventOut, Forecast, ForecastMonth, SubscriptionOut
from app.core.dependencies import CurrentUser, Today, UOWDep
from app.use_cases.planner import EventsUseCase, ForecastUseCase, RemindersUseCase

router = APIRouter(prefix="/calendar", tags=["Календарь и прогноз"])


def to_events(found, today: date) -> list[EventOut]:
    return [
        EventOut(charged_on=d, subscription=SubscriptionOut.from_domain(s, today))
        for d, s in found
    ]


@router.get("/events")
async def events(
    start: date, end: date, user_id: CurrentUser, uow: UOWDep, today: Today
) -> list[EventOut]:
    return to_events(await EventsUseCase(uow).execute(user_id, start, end), today)


@router.get("/reminders")
async def reminders(user_id: CurrentUser, uow: UOWDep, today: Today) -> list[EventOut]:
    return to_events(await RemindersUseCase(uow).execute(user_id, today), today)


@router.get("/forecast")
async def forecast(user_id: CurrentUser, uow: UOWDep, today: Today) -> Forecast:
    rows = await ForecastUseCase(uow).execute(user_id, today)
    return Forecast(
        months=[ForecastMonth(month=f"{d:%Y-%m}", total_rub=v) for d, v in rows],
        total_rub=sum((v for _, v in rows), Decimal(0)),
    )
