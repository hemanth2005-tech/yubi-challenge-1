from __future__ import annotations

import calendar as py_calendar
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import FrozenSet


class BusinessDayConvention(str, Enum):
    UNADJUSTED = "UNADJUSTED"
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    PRECEDING = "PRECEDING"


@dataclass(frozen=True)
class HolidayCalendar:
    """Pluggable holiday calendar. Weekends (Sat/Sun) are always non-business days."""

    name: str = "WEEKEND_ONLY"
    holidays: FrozenSet[date] = field(default_factory=frozenset)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.holidays

    def adjust(self, d: date, convention: BusinessDayConvention) -> date:
        if convention == BusinessDayConvention.UNADJUSTED or self.is_business_day(d):
            return d

        if convention == BusinessDayConvention.FOLLOWING:
            curr = d
            while not self.is_business_day(curr):
                curr += timedelta(days=1)
            return curr

        if convention == BusinessDayConvention.PRECEDING:
            curr = d
            while not self.is_business_day(curr):
                curr -= timedelta(days=1)
            return curr

        if convention == BusinessDayConvention.MODIFIED_FOLLOWING:
            curr = d
            while not self.is_business_day(curr):
                curr += timedelta(days=1)
            if curr.month != d.month:
                curr = d
                while not self.is_business_day(curr):
                    curr -= timedelta(days=1)
            return curr

        raise ValueError(f"Unsupported business day convention: {convention}")


def is_month_end(d: date) -> bool:
    return d.day == py_calendar.monthrange(d.year, d.month)[1]


def add_months(d: date, months: int, eom: bool = False) -> date:
    """Add (or subtract) calendar months, preserving end-of-month if eom=True."""
    total_months = (d.year * 12 + (d.month - 1)) + months
    year, month_zero = divmod(total_months, 12)
    month = month_zero + 1
    last_day = py_calendar.monthrange(year, month)[1]
    if eom and is_month_end(d):
        day = last_day
    else:
        day = min(d.day, last_day)
    return date(year, month, day)