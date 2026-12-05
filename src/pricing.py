from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import List, Tuple

from src.curves import ZeroCurve
from src.daycount import year_fraction
from src.instruments import Bond, Frequency
from src.schedule import CashFlowPeriod, generate_schedule


@dataclass(frozen=True)
class PriceResult:
    clean_price: float
    dirty_price: float
    accrued_interest: float


def validate_settlement(bond: Bond, settlement: date) -> None:
    if settlement < bond.issue_date:
        raise ValueError(
            f"settlement ({settlement}) cannot be before issue_date ({bond.issue_date})"
        )
    if settlement >= bond.maturity_date:
        raise ValueError(
            f"settlement ({settlement}) must be strictly before maturity_date ({bond.maturity_date})"
        )


def compute_accrued_interest(
    bond: Bond,
    settlement: date,
    schedule: List[CashFlowPeriod] | None = None,
) -> float:
    validate_settlement(bond, settlement)
    if bond.frequency == Frequency.ZERO or bond.coupon_rate == 0.0:
        return 0.0

    periods = schedule if schedule is not None else generate_schedule(bond)
    for p in periods:
        if p.accrual_start <= settlement < p.accrual_end:
            alpha = year_fraction(p.accrual_start, settlement, bond.day_count, eom=bond.eom)
            return bond.face_value * bond.coupon_rate * alpha
    return 0.0


def _future_cash_flows(
    bond: Bond,
    settlement: date,
    schedule: List[CashFlowPeriod] | None = None,
) -> Tuple[List[float], List[float]]:
    """Return (times_in_years, cash_flows) for all periods paying strictly after settlement."""
    periods = schedule if schedule is not None else generate_schedule(bond)
    times: List[float] = []
    cfs: List[float] = []
    for p in periods:
        if p.payment_date > settlement:
            t = year_fraction(settlement, p.payment_date, bond.day_count, eom=bond.eom)
            times.append(t)
            cfs.append(p.total_cash_flow)
    if not cfs:
        raise ValueError("No future cash flows remaining after settlement date")
    return times, cfs


def price_from_yield(
    bond: Bond,
    settlement: date,
    ytm: float,
    schedule: List[CashFlowPeriod] | None = None,
) -> PriceResult:
    validate_settlement(bond, settlement)
    m = bond.effective_compounding_freq
    if ytm <= -float(m):
        raise ValueError(f"Yield ({ytm}) must be strictly greater than -m ({-m})")

    periods = schedule if schedule is not None else generate_schedule(bond)
    times, cfs = _future_cash_flows(bond, settlement, periods)
    ai = compute_accrued_interest(bond, settlement, periods)

    base = 1.0 + ytm / m
    dirty = sum(cf / (base ** (m * t)) for t, cf in zip(times, cfs))
    clean = dirty - ai
    return PriceResult(clean_price=clean, dirty_price=dirty, accrued_interest=ai)


def price_from_curve(
    bond: Bond,
    settlement: date,
    curve: ZeroCurve,
    schedule: List[CashFlowPeriod] | None = None,
) -> PriceResult:
    validate_settlement(bond, settlement)
    periods = schedule if schedule is not None else generate_schedule(bond)
    times, cfs = _future_cash_flows(bond, settlement, periods)
    ai = compute_accrued_interest(bond, settlement, periods)

    dirty = sum(cf * curve.discount_factor(t) for t, cf in zip(times, cfs))
    clean = dirty - ai
    return PriceResult(clean_price=clean, dirty_price=dirty, accrued_interest=ai)


def yield_from_price(
    bond: Bond,
    settlement: date,
    target_price: float,
    is_clean: bool = True,
    tol: float = 1e-12,
    max_iter: int = 100,
    schedule: List[CashFlowPeriod] | None = None,
) -> float:
    """Solve YTM using safeguarded Newton-Raphson with bisection fallback."""
    validate_settlement(bond, settlement)
    periods = schedule if schedule is not None else generate_schedule(bond)
    ai = compute_accrued_interest(bond, settlement, periods)
    target_dirty = target_price + ai if is_clean else target_price
    if target_dirty <= 0.0:
        raise ValueError(f"Target dirty price must be positive, got {target_dirty}")

    times, cfs = _future_cash_flows(bond, settlement, periods)
    m = bond.effective_compounding_freq

    # Closed-form fast path for single remaining cash flow / zero-coupon bonds
    if len(cfs) == 1:
        t = times[0]
        cf = cfs[0]
        return m * ((cf / target_dirty) ** (1.0 / (m * t)) - 1.0)

    def f_and_df(y: float) -> Tuple[float, float]:
        base = 1.0 + y / m
        if base <= 0.0:
            return math.inf, -math.inf
        val = 0.0
        dval = 0.0
        try:
            for t, cf in zip(times, cfs):
                mt = m * t
                df = base ** (-mt)
                val += cf * df
                dval -= t * cf * df / base
        except OverflowError:
            return math.inf, -math.inf
        if not math.isfinite(val):
            return math.inf, -math.inf
        return val - target_dirty, dval

    # Start with a numerically safe bracket [low, high] and expand only if needed
    low = -0.25
    high = 1.0
    f_low, _ = f_and_df(low)
    while f_low < 0.0:
        low = 0.5 * (low - float(m))
        if low <= -float(m) + 1e-12:
            raise ValueError("Price exceeds maximum attainable value for valid yield domain")
        f_low, _ = f_and_df(low)

    f_high, _ = f_and_df(high)
    while f_high > 0.0:
        high *= 2.0
        if high > 1e6:
            raise ValueError("Failed to bracket YTM upper bound")
        f_high, _ = f_and_df(high)

    y = bond.coupon_rate if low < bond.coupon_rate < high else 0.5 * (low + high)

    for _ in range(max_iter):
        fy, dfy = f_and_df(y)
        if abs(fy) < tol:
            return y

        if fy > 0.0:
            low = y
        else:
            high = y

        if math.isfinite(dfy) and abs(dfy) > 1e-14:
            y_new = y - fy / dfy
            if low < y_new < high:
                y = y_new
            else:
                y = 0.5 * (low + high)
        else:
            y = 0.5 * (low + high)

        if abs(high - low) < 1e-13:
            return y

    return y
