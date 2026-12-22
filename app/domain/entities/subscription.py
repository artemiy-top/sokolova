from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.domain.exceptions import InvalidInput
from app.domain.services import calendar

PERIODS = (1, 3, 12)  # месяц, квартал, год
CATEGORIES = ("Развлечения", "Работа", "Связь", "Облако", "Бизнес", "Другое")
DEFAULT_CATEGORY = "Другое"


@dataclass(frozen=True)
class Subscription:
    id: UUID
    user_id: UUID
    name: str
    amount: Decimal
    currency: str
    period_months: int
    start: date
    last_day: bool = False
    remind_days: int = 3
    category: str = DEFAULT_CATEGORY

    def __post_init__(self):
        if not 1 <= len(self.name.strip()) <= 120:
            raise InvalidInput("Название: от 1 до 120 символов")
        if not Decimal(0) < self.amount <= Decimal(10_000_000):
            raise InvalidInput("Сумма должна быть больше нуля")
        if self.amount.as_tuple().exponent < -2:
            raise InvalidInput("В сумме не больше двух знаков после запятой")
        if not (len(self.currency) == 3 and self.currency.isascii()
                and self.currency.isupper()):
            raise InvalidInput("Код валюты: три латинские буквы")
        if self.period_months not in PERIODS:
            raise InvalidInput("Период: 1, 3 или 12 месяцев")
        if not 0 <= self.remind_days <= 30:
            raise InvalidInput("Напоминание: от 0 до 30 дней")
        if not 2000 <= self.start.year <= 2100:
            raise InvalidInput("Дата первого списания: 2000–2100 годы")

        if self.category not in CATEGORIES:
            raise InvalidInput("Неизвестная категория")

    def charges(self, begin: date, end: date) -> list[date]:
        return calendar.charges(
            self.start, self.period_months, self.last_day, begin, end
        )

    def next_charge(self, today: date) -> date:
        return calendar.next_charge(
            self.start, self.period_months, self.last_day, today
        )
