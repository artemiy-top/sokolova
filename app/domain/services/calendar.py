"""Чистая календарная логика без FastAPI и БД: правила дат списаний."""
from calendar import monthrange
from datetime import date


def charge_date(start: date, months: int, last_day: bool = False) -> date:
    """Дата списания через months месяцев; всегда считается от даты начала."""
    years, month0 = divmod(start.month - 1 + months, 12)
    year, month = start.year + years, month0 + 1
    last = monthrange(year, month)[1]
    return date(year, month, last if last_day else min(start.day, last))


def charges(
    start: date, period: int, last_day: bool, begin: date, end: date
) -> list[date]:
    """Все даты списаний в отрезке [begin, end]."""
    result, n = [], 0
    while (day := charge_date(start, n * period, last_day)) <= end:
        if day >= begin:
            result.append(day)
        n += 1
    return result


def next_charge(start: date, period: int, last_day: bool, today: date) -> date:
    """Ближайшее списание не раньше today."""
    n = 0
    while (day := charge_date(start, n * period, last_day)) < today:
        n += 1
    return day


def month_bounds(today: date, offset: int) -> tuple[date, date]:
    """Первый и последний день месяца, сдвинутого от текущего на offset."""
    first = charge_date(today.replace(day=1), offset)
    return first, charge_date(first, 0, last_day=True)
