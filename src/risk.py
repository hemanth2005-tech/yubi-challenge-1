from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List

from src.instruments import Bond
from src.pricing import _future_cash_flows, price_from_yield, validate_settlement
from src.schedule import CashFlowPeriod, generate_schedule


@dataclass(frozen=True)
class RiskMetrics:
    dirty_price: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float
    price_semi_elasticity: float  # (dP/P) / dy = -D_mod
    yield_elasticity_of_price: float  # (dP/P) / (dy/y) = -y * D_mod


@dataclass(frozen=True)
class DemandScenarioResult:
    base_price: float
    shocked_price: float
    price_pct_change: float
    base_demand: float
    shocked_demand: float
    demand_pct_change: float


def compute_risk_metrics(
    bond: Bond,
    settlement: date,
    ytm: float,
    schedule: List[CashFlowPeriod] | None = None,
) -> RiskMetrics:
    validate_settlement(bond, settlement)
    m = bond.effective_compounding_freq
    if ytm <= -float(m):
        raise ValueError(f"Yield ({ytm}) must be strictly greater than -m ({-m})")

    periods = schedule if schedule is not None else generate_schedule(bond)
    times, cfs = _future_cash_flows(bond, settlement, periods)
    base = 1.0 + ytm / m

    dirty = 0.0
    weighted_t = 0.0
    weighted_conv = 0.0

    for t, cf in zip(times, cfs):
        pv = cf / (base ** (m * t))
        dirty += pv
        weighted_t += t * pv
        weighted_conv += t * (t + 1.0 / m) * pv / (base * base)

    mac_dur = weighted_t / dirty
    mod_dur = mac_dur / base
    convexity = weighted_conv / dirty
    dv01 = mod_dur * dirty * 1e-4

    return RiskMetrics(
        dirty_price=dirty,
        macaulay_duration=mac_dur,
        modified_duration=mod_dur,
        convexity=convexity,
        dv01=dv01,
        price_semi_elasticity=-mod_dur,
        yield_elasticity_of_price=-ytm * mod_dur,
    )


def finite_difference_dv01(
    bond: Bond,
    settlement: date,
    ytm: float,
    bump: float = 1e-4,
    schedule: List[CashFlowPeriod] | None = None,
) -> float:
    """Central finite-difference DV01 for cross-checking analytical DV01."""
    p_down = price_from_yield(bond, settlement, ytm - bump, schedule=schedule).dirty_price
    p_up = price_from_yield(bond, settlement, ytm + bump, schedule=schedule).dirty_price
    return (p_down - p_up) / (2.0 * bump) * 1e-4


def demand_sensitivity_scenario(
    bond: Bond,
    settlement: date,
    base_ytm: float,
    yield_shock: float,
    base_demand: float = 1000.0,
    demand_elasticity: float = -1.5,
) -> DemandScenarioResult:
    """Map a yield shock -> bond price change -> constant-elasticity demand response."""
    if base_demand <= 0.0:
        raise ValueError("base_demand must be positive")
    p0 = price_from_yield(bond, settlement, base_ytm).dirty_price
    p1 = price_from_yield(bond, settlement, base_ytm + yield_shock).dirty_price
    q1 = base_demand * ((p1 / p0) ** demand_elasticity)
    return DemandScenarioResult(
        base_price=p0,
        shocked_price=p1,
        price_pct_change=(p1 - p0) / p0,
        base_demand=base_demand,
        shocked_demand=q1,
        demand_pct_change=(q1 - base_demand) / base_demand,
    )