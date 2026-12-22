from datetime import date

import pytest

from app.domain.services.calendar import charge_date, charges, month_bounds, next_charge


@pytest.mark.parametrize(
    "start, months, last, expected",
    [
        (date(2027, 1, 31), 1, False, date(2027, 2, 28)),
        (date(2027, 1, 31), 2, False, date(2027, 3, 31)),  # день не «съезжает»
        (date(2027, 2, 28), 1, True, date(2027, 3, 31)),  # последний день месяца
        (date(2027, 2, 28), 1, False, date(2027, 3, 28)),
        (date(2028, 2, 29), 12, False, date(2029, 2, 28)),  # годовой цикл
        (date(2028, 2, 29), 48, False, date(2032, 2, 29)),
        (date(2026, 12, 15), 1, False, date(2027, 1, 15)),  # переход через год
    ],
)
def test_charge_date(start, months, last, expected):
    assert charge_date(start, months, last) == expected


def test_charges_leap_february():
    found = charges(date(2027, 11, 30), 1, True, date(2028, 1, 1), date(2028, 3, 31))
    assert found == [date(2028, 1, 31), date(2028, 2, 29), date(2028, 3, 31)]


def test_charges_yearly_window():
    assert charges(date(2024, 2, 29), 12, False, date(2025, 1, 1), date(2025, 12, 31)) == [
        date(2025, 2, 28)
    ]


def test_next_charge():
    assert next_charge(date(2026, 1, 31), 1, True, date(2026, 12, 14)) == date(2026, 12, 31)
    assert next_charge(date(2030, 5, 1), 1, False, date(2026, 12, 14)) == date(2030, 5, 1)
    assert next_charge(date(2026, 12, 14), 3, False, date(2026, 12, 14)) == date(2026, 12, 14)


def test_month_bounds():
    assert month_bounds(date(2027, 12, 20), 2) == (date(2028, 2, 1), date(2028, 2, 29))
