from __future__ import annotations

import calendar
from datetime import date
from enum import Enum


class DayCountConvention(str, Enum):
    THIRTY_360_US = "30/360_US"
    THIRTY_E_360 = "30E/360"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT_ISDA"


def _is_last_day_of_feb(d: date) -> bool:
    return d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]


def year_fraction(
    start: date,
    end: date,
    convention: DayCountConvention,
    eom: bool = True,
) -> float:
    """Compute day-count fraction alpha(start, end) for start <= end."""
    if end < start:
        raise ValueError(f"end date ({end}) must be >= start date ({start})")
    if start == end:
        return 0.0

    if convention == DayCountConvention.ACT_360:
        return (end - start).days / 360.0

    if convention == DayCountConvention.ACT_365F:
        return (end - start).days / 365.0

    if convention == DayCountConvention.THIRTY_360_US:
        d1, m1, y1 = start.day, start.month, start.year
        d2, m2, y2 = end.day, end.month, end.year

        if eom and _is_last_day_of_feb(start) and _is_last_day_of_feb(end):
            d2 = 30
        if eom and _is_last_day_of_feb(start):
            d1 = 30
        if d2 == 31 and d1 in (30, 31):
            d2 = 30
        if d1 == 31:
            d1 = 30

        return (360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)) / 360.0

    if convention == DayCountConvention.THIRTY_E_360:
        d1 = 30 if start.day == 31 else start.day
        d2 = 30 if end.day == 31 else end.day
        return (
            360 * (end.year - start.year)
            + 30 * (end.month - start.month)
            + (d2 - d1)
        ) / 360.0

    if convention == DayCountConvention.ACT_ACT_ISDA:
        if start.year == end.year:
            denom = 366.0 if calendar.isleap(start.year) else 365.0
            return (end - start).days / denom

        total = 0.0
        # First partial year: [start, Jan 1 of start.year + 1)
        next_jan1 = date(start.year + 1, 1, 1)
        denom_start = 366.0 if calendar.isleap(start.year) else 365.0
        total += (next_jan1 - start).days / denom_start

        # Full intermediate years
        total += max(0, end.year - start.year - 1)

        # Last partial year: [Jan 1 of end.year, end)
        end_jan1 = date(end.year, 1, 1)
        denom_end = 366.0 if calendar.isleap(end.year) else 365.0
        total += (end - end_jan1).days / denom_end
        return total

    raise ValueError(f"Unsupported day-count convention: {convention}")