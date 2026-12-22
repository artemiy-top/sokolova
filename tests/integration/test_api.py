import os
from datetime import date
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core import dependencies
from app.infrastructure.database.models import UserRow
from app.main import create_app

API = "/api/v1"


@pytest.fixture
async def api(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Укажите TEST_DATABASE_URL для базы с применёнными миграциями")
    engine = create_async_engine(make_url(url).set(drivername="postgresql+asyncpg"))
    sessions = async_sessionmaker(engine)
    monkeypatch.setattr(dependencies, "sessions", sessions)
    app = create_app()
    app.dependency_overrides[dependencies.local_today] = lambda: date(2026, 12, 14)
    logins: list[str] = []
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client, logins
    finally:
        async with sessions.begin() as session:  # каскадом удалятся данные
            await session.execute(delete(UserRow).where(UserRow.login.in_(logins)))
        await engine.dispose()


async def signup(client, logins) -> dict:
    login = f"user{uuid4().hex[:10]}"
    logins.append(login)
    response = await client.post(
        f"{API}/auth/register", json={"login": login, "password": "secret123"}
    )
    assert response.status_code == 201
    return {"login": login, "headers": {"Authorization": "Bearer " + response.json()["access_token"]}}


async def test_auth(api):
    client, logins = api
    user = await signup(client, logins)
    creds = {"login": user["login"], "password": "secret123"}
    assert (await client.post(f"{API}/auth/register", json=creds)).status_code == 409
    wrong = {**creds, "password": "wrong-pass1"}
    assert (await client.post(f"{API}/auth/login", json=wrong)).status_code == 401
    assert (await client.post(f"{API}/auth/login", json=creds)).status_code == 200
    short = {"login": "ab", "password": "secret123"}
    assert (await client.post(f"{API}/auth/register", json=short)).status_code == 422
    assert (await client.get(f"{API}/subscriptions")).status_code == 401


async def test_subscriptions_and_forecast(api):
    client, logins = api
    me = (await signup(client, logins))["headers"]
    body = {
        "name": "Облако", "amount": "9.99", "currency": "USD", "period_months": 1,
        "start": "2026-01-31", "last_day": True, "remind_days": 3,
    }
    for bad in ({"amount": "0"}, {"currency": "XXX"}, {"period_months": 5}):
        response = await client.post(f"{API}/subscriptions", json={**body, **bad}, headers=me)
        assert response.status_code == 422
    created = await client.post(f"{API}/subscriptions", json=body, headers=me)
    assert created.status_code == 201
    sub = created.json()
    assert sub["next_charge"] == "2026-12-31"

    events = await client.get(
        f"{API}/calendar/events", params={"start": "2027-02-01", "end": "2027-02-28"}, headers=me
    )
    assert [e["charged_on"] for e in events.json()] == ["2027-02-28"]
    forecast = (await client.get(f"{API}/calendar/forecast", headers=me)).json()
    assert len(forecast["months"]) == 12
    assert forecast["months"][0] == {"month": "2026-12", "total_rub": "899.10"}

    rates = await client.put(f"{API}/rates/USD", json={"rate": "100"}, headers=me)
    assert rates.status_code == 200
    forecast = (await client.get(f"{API}/calendar/forecast", headers=me)).json()
    assert forecast["months"][0]["total_rub"] == "999.00"
    assert (await client.put(f"{API}/rates/RUB", json={"rate": "2"}, headers=me)).status_code == 422

    body["name"] = "Облако Pro"
    updated = await client.put(f"{API}/subscriptions/{sub['id']}", json=body, headers=me)
    assert updated.json()["name"] == "Облако Pro"
    assert (await client.delete(f"{API}/subscriptions/{sub['id']}", headers=me)).status_code == 204
    assert (await client.get(f"{API}/subscriptions", headers=me)).json() == []


async def test_users_are_isolated(api):
    client, logins = api
    first = (await signup(client, logins))["headers"]
    second = (await signup(client, logins))["headers"]
    body = {
        "name": "Домен", "amount": "15", "currency": "EUR", "period_months": 12,
        "start": "2024-02-29", "last_day": False, "remind_days": 7,
    }
    sub = (await client.post(f"{API}/subscriptions", json=body, headers=first)).json()
    assert (await client.get(f"{API}/subscriptions", headers=second)).json() == []
    path = f"{API}/subscriptions/{sub['id']}"
    assert (await client.put(path, json=body, headers=second)).status_code == 404
    assert (await client.delete(path, headers=second)).status_code == 404
    assert len((await client.get(f"{API}/subscriptions", headers=first)).json()) == 1


async def test_category_and_profile(api):
    client, logins = api
    user = await signup(client, logins)
    me = user["headers"]
    profile = (await client.get(f"{API}/auth/me", headers=me)).json()
    assert profile["login"] == user["login"] and profile["created_at"]
    assert (await client.get(f"{API}/auth/me")).status_code == 401

    body = {
        "name": "Диск", "amount": "100", "currency": "RUB", "period_months": 1,
        "start": "2026-12-01",
    }
    url = f"{API}/subscriptions"
    bad = await client.post(url, json={**body, "category": "??"}, headers=me)
    assert bad.status_code == 422
    sub = (await client.post(url, json={**body, "category": "Облако"}, headers=me)).json()
    assert sub["category"] == "Облако"
    # старое окно не присылает категорию: она должна сохраниться
    updated = await client.put(f"{url}/{sub['id']}", json=body, headers=me)
    assert updated.json()["category"] == "Облако"
