"""Модели окна: то, что приходит с сервера."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

PERIODS = {"Ежемесячно": 1, "Ежеквартально": 3, "Ежегодно": 12}


@dataclass
class Subscription:
    name: str
    amount: Decimal
    currency: str
    period: int              # длина цикла в месяцах
    start: date              # дата первого списания
    last_day: bool = False   # всегда в последний день месяца
    remind_days: int = 3     # за сколько дней напоминать
    id: str = ""             # UUID с сервера
    next_charge: date | None = None
