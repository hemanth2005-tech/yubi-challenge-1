from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List

from src.calendar import add_months, is_month_end
from src.daycount import year_fraction
from src.instruments import Bond, Frequency, StubType


@dataclass(frozen=True)
class CashFlowPeriod:
    accrual_start: date
    accrual_end: date
    payment_date: date
    accrual_factor: float
    coupon_amount: float
    principal_amount: float

    @property
    def total_cash_flow(self) -> float:
        return self.coupon_amount + self.principal_amount


def generate_schedule(bond: Bond) -> List[CashFlowPeriod]:
    """Generate cash-flow schedule backward from maturity with stub & BDC handling."""
    if bond.frequency == Frequency.ZERO:
        pay_date = bond.calendar.adjust(bond.maturity_date, bond.bdc)
        return [
            CashFlowPeriod(
                accrual_start=bond.issue_date,
                accrual_end=bond.maturity_date,
                payment_date=pay_date,
                accrual_factor=0.0,
                coupon_amount=0.0,
                principal_amount=bond.face_value,
            )
        ]

    months_step = 12 // int(bond.frequency.value)
    apply_eom = bond.eom and is_month_end(bond.maturity_date)

    # Generate unadjusted dates backward from maturity
    unadjusted: List[date] = [bond.maturity_date]
    k = 1
    while True:
        prev_date = add_months(bond.maturity_date, -k * months_step, eom=apply_eom)
        if prev_date <= bond.issue_date:
            break
        unadjusted.append(prev_date)
        k += 1

    # Handle stub at the front
    if unadjusted[-1] != bond.issue_date:
        if bond.stub_type == StubType.LONG_FIRST and len(unadjusted) >= 2:
            # Merge short first stub into the next period
            unadjusted[-1] = bond.issue_date
        else:
            unadjusted.append(bond.issue_date)

    unadjusted.reverse()

    periods: List[CashFlowPeriod] = []
    n_periods = len(unadjusted) - 1
    for i in range(n_periods):
        a_start = unadjusted[i]
        a_end = unadjusted[i + 1]
        pay_date = bond.calendar.adjust(a_end, bond.bdc)
        alpha = year_fraction(a_start, a_end, bond.day_count, eom=bond.eom)
        coupon = bond.face_value * bond.coupon_rate * alpha
        principal = bond.face_value if i == n_periods - 1 else 0.0
        periods.append(
            CashFlowPeriod(
                accrual_start=a_start,
                accrual_end=a_end,
                payment_date=pay_date,
                accrual_factor=alpha,
                coupon_amount=coupon,
                principal_amount=principal,
            )
        )
    return periods