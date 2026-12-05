from datetime import date
from decimal import Decimal, getcontext
import pytest

from src.curves import ZeroCurve
from src.daycount import DayCountConvention, year_fraction
from src.instruments import Bond, Frequency
from src.pricing import price_from_curve, price_from_yield, yield_from_price
from src.risk import compute_risk_metrics, demand_sensitivity_scenario, finite_difference_dv01
from src.schedule import generate_schedule


def test_decimal_reference_parity():
    """Verify float64 pricer matches 28-digit Decimal reference within 1e-9."""
    getcontext().prec = 28
    bond = Bond(
        issue_date=date(2024, 1, 15),
        maturity_date=date(2029, 1, 15),
        coupon_rate=0.065,
        frequency=Frequency.SEMI_ANNUAL,
        day_count=DayCountConvention.THIRTY_360_US,
    )
    settlement = date(2025, 4, 10)
    ytm = 0.0725

    res = price_from_yield(bond, settlement, ytm)

    # Independent Decimal calculation
    m = Decimal(2)
    y_dec = Decimal(str(ytm))
    base = Decimal(1) + y_dec / m
    dirty_dec = Decimal(0)
    for p in generate_schedule(bond):
        if p.payment_date > settlement:
            t_dec = Decimal(str(year_fraction(settlement, p.payment_date, bond.day_count)))
            cf_dec = Decimal(str(p.total_cash_flow))
            dirty_dec += cf_dec / (base ** (m * t_dec))

    assert abs(res.dirty_price - float(dirty_dec)) < 1e-9


def test_zero_curve_pricing():
    bond = Bond(
        issue_date=date(2025, 1, 15),
        maturity_date=date(2027, 1, 15),
        coupon_rate=0.06,
        frequency=Frequency.ANNUAL,
    )
    curve = ZeroCurve.from_sequences([0.5, 1.0, 2.0, 5.0], [0.05, 0.055, 0.06, 0.065])
    res = price_from_curve(bond, date(2025, 1, 15), curve)
    assert 95.0 < res.clean_price < 105.0
    assert res.accrued_interest == 0.0


def test_negative_yield_allowed():
    bond = Bond(
        issue_date=date(2025, 1, 15),
        maturity_date=date(2028, 1, 15),
        coupon_rate=0.02,
        frequency=Frequency.ANNUAL,
    )
    res = price_from_yield(bond, date(2025, 1, 15), ytm=-0.01)
    assert res.dirty_price > 100.0
    recovered = yield_from_price(bond, date(2025, 1, 15), res.clean_price, is_clean=True)
    assert abs(recovered - (-0.01)) < 1e-10


def test_demand_sensitivity():
    bond = Bond(
        issue_date=date(2025, 1, 15),
        maturity_date=date(2030, 1, 15),
        coupon_rate=0.06,
        frequency=Frequency.SEMI_ANNUAL,
    )
    scen = demand_sensitivity_scenario(bond, date(2025, 1, 15), base_ytm=0.06, yield_shock=0.01)
    # Yield up -> price down -> demand up (since demand_elasticity < 0)
    assert scen.shocked_price < scen.base_price
    assert scen.shocked_demand > scen.base_demand


def test_input_validation_errors():
    with pytest.raises(ValueError):
        Bond(date(2026, 1, 1), date(2025, 1, 1), 0.05)  # maturity before issue

    bond = Bond(date(2025, 1, 1), date(2026, 1, 1), 0.05)
    with pytest.raises(ValueError):
        price_from_yield(bond, date(2026, 1, 2), 0.05)  # maturity before settlement