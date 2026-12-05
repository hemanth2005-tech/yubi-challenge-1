from datetime import date, timedelta
import pytest
from hypothesis import given, settings, strategies as st

from src.calendar import BusinessDayConvention
from src.daycount import DayCountConvention
from src.instruments import Bond, Frequency
from src.pricing import price_from_yield, yield_from_price
from src.risk import compute_risk_metrics, finite_difference_dv01
from src.schedule import generate_schedule


def test_par_bond_on_coupon_date():
    bond = Bond(
        issue_date=date(2025, 1, 15),
        maturity_date=date(2030, 1, 15),
        coupon_rate=0.06,
        frequency=Frequency.SEMI_ANNUAL,
        day_count=DayCountConvention.THIRTY_360_US,
        bdc=BusinessDayConvention.UNADJUSTED,
    )
    res = price_from_yield(bond, date(2025, 7, 15), ytm=0.06)
    assert abs(res.clean_price - 100.0) < 1e-10
    assert abs(res.accrued_interest) < 1e-12


def test_zero_coupon_closed_form_parity():
    bond = Bond(
        issue_date=date(2025, 1, 1),
        maturity_date=date(2030, 1, 1),
        coupon_rate=0.0,
        frequency=Frequency.ZERO,
        day_count=DayCountConvention.ACT_365F,
        bdc=BusinessDayConvention.UNADJUSTED,
    )
    settlement = date(2025, 7, 2)
    ytm = 0.065
    res = price_from_yield(bond, settlement, ytm)
    t = (date(2030, 1, 1) - settlement).days / 365.0
    expected = 100.0 / ((1.0 + ytm) ** t)
    assert abs(res.dirty_price - expected) < 1e-12
    assert abs(yield_from_price(bond, settlement, res.dirty_price, is_clean=False) - ytm) < 1e-12


def test_determinism_bit_identical():
    bond = Bond(date(2024, 6, 15), date(2034, 6, 15), 0.0725, Frequency.SEMI_ANNUAL)
    s = date(2025, 11, 20)
    r1 = price_from_yield(bond, s, 0.068)
    r2 = price_from_yield(bond, s, 0.068)
    assert r1 == r2


@settings(max_examples=75, deadline=None)
@given(
    years=st.integers(min_value=1, max_value=20),
    coupon=st.floats(min_value=0.005, max_value=0.15, allow_nan=False, allow_infinity=False),
    ytm=st.floats(min_value=-0.03, max_value=0.20, allow_nan=False, allow_infinity=False),
    freq=st.sampled_from([Frequency.ANNUAL, Frequency.SEMI_ANNUAL, Frequency.QUARTERLY]),
    dc=st.sampled_from(list(DayCountConvention)),
    settle_offset=st.integers(min_value=0, max_value=300),
)
def test_property_invariants(years, coupon, ytm, freq, dc, settle_offset):
    issue = date(2025, 1, 15)
    maturity = date(2025 + years, 1, 15)
    settlement = issue + timedelta(days=settle_offset)
    if settlement >= maturity:
        settlement = issue

    bond = Bond(
        issue_date=issue,
        maturity_date=maturity,
        coupon_rate=coupon,
        frequency=freq,
        day_count=dc,
    )
    sched = generate_schedule(bond)

    # 1. Cash flows sum to principal + total coupons
    total_cf = sum(p.total_cash_flow for p in sched)
    total_coupons = sum(p.coupon_amount for p in sched)
    assert abs(total_cf - (bond.face_value + total_coupons)) < 1e-10

    # 2. Clean + accrued == dirty
    res = price_from_yield(bond, settlement, ytm, schedule=sched)
    assert abs((res.clean_price + res.accrued_interest) - res.dirty_price) < 1e-11

    # 3. Monotonicity: price decreases as yield increases
    res_up = price_from_yield(bond, settlement, ytm + 0.005, schedule=sched)
    assert res_up.dirty_price < res.dirty_price

    # 4. Round-trip price(yield(price)) < 1e-10
    solved_y = yield_from_price(bond, settlement, res.clean_price, is_clean=True, schedule=sched)
    round_trip = price_from_yield(bond, settlement, solved_y, schedule=sched).clean_price
    assert abs(round_trip - res.clean_price) < 1e-10

    # 5. Convexity > 0 and analytical DV01 matches finite difference
    risk = compute_risk_metrics(bond, settlement, ytm, schedule=sched)
    assert risk.convexity > 0.0
    fd_dv01 = finite_difference_dv01(bond, settlement, ytm, schedule=sched)
    assert abs(risk.dv01 - fd_dv01) < 1e-5