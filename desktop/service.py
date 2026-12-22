
from datetime import date
from decimal import Decimal

from .api_client import ApiClient
from .models import Subscription


def parse(data: dict) -> Subscription:
    return Subscription(
        data["name"], Decimal(data["amount"]), data["currency"],
        data["period_months"], date.fromisoformat(data["start"]),
        data["last_day"], data["remind_days"], data["id"],
        date.fromisoformat(data["next_charge"]),
    )


def parse_events(items: list[dict]) -> list[tuple[date, Subscription]]:
    return [
        (date.fromisoformat(i["charged_on"]), parse(i["subscription"])) for i in items
    ]


class RemoteService:
    def __init__(self, api: ApiClient):
        self.api = api
        self.items: dict[str, Subscription] = {}
        self.rates: dict[str, Decimal] = {}

    def reload(self) -> None:
        """Обновляет подписки и курсы с сервера."""
        subs = self.api.request("GET", "/subscriptions")
        rates = self.api.request("GET", "/rates")
        self.items = {s["id"]: parse(s) for s in subs}
        self.rates = {code: Decimal(rate) for code, rate in rates.items()}

    def save(self, sub: Subscription) -> None:
        body = {
            "name": sub.name, "amount": str(sub.amount), "currency": sub.currency,
            "period_months": sub.period, "start": sub.start.isoformat(),
            "last_day": sub.last_day, "remind_days": sub.remind_days,
        }
        if sub.id:
            self.api.request("PUT", f"/subscriptions/{sub.id}", json=body)
        else:
            self.api.request("POST", "/subscriptions", json=body)

    def delete(self, sub_id: str) -> None:
        self.api.request("DELETE", f"/subscriptions/{sub_id}")

    def set_rate(self, code: str, rate: Decimal) -> None:
        self.api.request("PUT", f"/rates/{code}", json={"rate": str(rate)})

    def events(self, begin: date, end: date) -> list[tuple[date, Subscription]]:
        params = {"start": begin.isoformat(), "end": end.isoformat()}
        return parse_events(self.api.request("GET", "/calendar/events", params=params))

    def reminders(self) -> list[tuple[date, Subscription]]:
        return parse_events(self.api.request("GET", "/calendar/reminders"))

    def forecast(self) -> list[tuple[str, Decimal]]:
        data = self.api.request("GET", "/calendar/forecast")
        return [
            (f"{m['month'][5:]}.{m['month'][:4]}", Decimal(m["total_rub"]))
            for m in data["months"]
        ]
