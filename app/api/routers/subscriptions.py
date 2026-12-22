from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Response

from app.api.schemas import RateIn, SubscriptionIn, SubscriptionOut
from app.core.dependencies import CurrentUser, Today, UOWDep
from app.use_cases.rates import GetRates, SetRate
from app.use_cases.subscriptions import (
    CreateSubscription,
    DeleteSubscription,
    ListSubscriptions,
    SubscriptionData,
    UpdateSubscription,
)

router = APIRouter(tags=["Подписки"])


def to_data(body: SubscriptionIn) -> SubscriptionData:
    return SubscriptionData(**body.model_dump())


@router.get("/subscriptions")
async def list_subscriptions(
    user_id: CurrentUser, uow: UOWDep, today: Today
) -> list[SubscriptionOut]:
    subs = await ListSubscriptions(uow).execute(user_id)
    return [SubscriptionOut.from_domain(s, today) for s in subs]


@router.post("/subscriptions", status_code=201)
async def create(
    body: SubscriptionIn, user_id: CurrentUser, uow: UOWDep, today: Today
) -> SubscriptionOut:
    sub = await CreateSubscription(uow).execute(user_id, to_data(body))
    return SubscriptionOut.from_domain(sub, today)


@router.put("/subscriptions/{sub_id}")
async def update(
    sub_id: UUID, body: SubscriptionIn, user_id: CurrentUser, uow: UOWDep, today: Today
) -> SubscriptionOut:
    sub = await UpdateSubscription(uow).execute(user_id, sub_id, to_data(body))
    return SubscriptionOut.from_domain(sub, today)


@router.delete("/subscriptions/{sub_id}", status_code=204)
async def delete(sub_id: UUID, user_id: CurrentUser, uow: UOWDep) -> Response:
    await DeleteSubscription(uow).execute(user_id, sub_id)
    return Response(status_code=204)


@router.get("/rates")
async def get_rates(user_id: CurrentUser, uow: UOWDep) -> dict[str, Decimal]:
    return await GetRates(uow).execute(user_id)


@router.put("/rates/{code}")
async def set_rate(
    code: str, body: RateIn, user_id: CurrentUser, uow: UOWDep
) -> dict[str, Decimal]:
    return await SetRate(uow).execute(user_id, code, body.rate)
