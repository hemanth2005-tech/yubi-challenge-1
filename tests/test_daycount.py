from datetime import date
import pytest
from src.daycount import DayCountConvention, year_fraction


def test_act_360_and_act_365f():
    d1, d2 = date(2025, 1, 1), date(2025, 7, 1)  # 181 days
    assert year_fraction(d1, d2, DayCountConvention.ACT_360) == pytest.approx(181 / 360)
    assert year_fraction(d1, d2, DayCountConvention.ACT_365F) == pytest.approx(181 / 365)


def test_30_360_us_vs_30e_360():
    assert year_fraction(date(2025, 1, 31), date(2025, 3, 31), DayCountConvention.THIRTY_360_US) == pytest.approx(60 / 360)
    assert year_fraction(date(2025, 1, 31), date(2025, 3, 31), DayCountConvention.THIRTY_E_360) == pytest.approx(60 / 360)
    assert year_fraction(date(2025, 1, 15), date(2025, 3, 31), DayCountConvention.THIRTY_360_US) == pytest.approx(76 / 360)
    assert year_fraction(date(2025, 1, 15), date(2025, 3, 31), DayCountConvention.THIRTY_E_360) == pytest.approx(75 / 360)


def test_act_act_isda_leap_year():
    d1, d2 = date(2024, 12, 31), date(2025, 1, 2)
    expected = (1 / 366.0) + (1 / 365.0)
    assert year_fraction(d1, d2, DayCountConvention.ACT_ACT_ISDA) == pytest.approx(expected, rel=1e-12)


def test_invalid_date_order():
    with pytest.raises(ValueError):
        year_fraction(date(2025, 5, 1), date(2025, 4, 1), DayCountConvention.ACT_365F)
