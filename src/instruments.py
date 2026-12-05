from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from src.calendar import BusinessDayConvention, HolidayCalendar
from src.daycount import DayCountConvention


class Frequency(int, Enum):
    ZERO = 0
    ANNUAL = 1
    SEMI_ANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12


class StubType(str, Enum):
    SHORT_FIRST = "SHORT_FIRST"
    LONG_FIRST = "LONG_FIRST"


@dataclass(frozen=True)
class Bond:
    """Immutable fixed-rate or zero-coupon bond term sheet."""

    issue_date: date
    maturity_date: date
    coupon_rate: float  # Annual decimal, e.g., 0.06 for 6%
    frequency: Frequency = Frequency.SEMI_ANNUAL
    day_count: DayCountConvention = DayCountConvention.THIRTY_360_US
    face_value: float = 100.0
    bdc: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING
    calendar: HolidayCalendar = HolidayCalendar()
    eom: bool = True
    stub_type: StubType = StubType.SHORT_FIRST
    compounding_freq: int | None = None  # Defaults to frequency (or 1 for ZERO)
    bond_id: str = "BOND_0"

    def __post_init__(self) -> None:
        if self.maturity_date <= self.issue_date:
            raise ValueError(
                f"maturity_date ({self.maturity_date}) must be after issue_date ({self.issue_date})"
            )
        if self.face_value <= 0.0:
            raise ValueError(f"face_value must be positive, got {self.face_value}")
        if self.coupon_rate < 0.0:
            raise ValueError(f"coupon_rate cannot be negative, got {self.coupon_rate}")
        if self.frequency == Frequency.ZERO and self.coupon_rate != 0.0:
            raise ValueError(
                f"Zero-coupon bond must have coupon_rate == 0.0, got {self.coupon_rate}"
            )
        if self.compounding_freq is not None and self.compounding_freq <= 0:
            raise ValueError(
                f"compounding_freq must be positive, got {self.compounding_freq}"
            )

    @property
    def effective_compounding_freq(self) -> int:
        if self.compounding_freq is not None:
            return self.compounding_freq
        return 1 if self.frequency == Frequency.ZERO else int(self.frequency.value)