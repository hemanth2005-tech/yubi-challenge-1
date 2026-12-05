from datetime import date
from src.calendar import BusinessDayConvention, HolidayCalendar
from src.instruments import Bond, Frequency, StubType
from src.schedule import generate_schedule


def test_short_vs_long_first_stub():
    bond_short = Bond(
        issue_date=date(2025, 3, 15),
        maturity_date=date(2026, 7, 15),
        coupon_rate=0.06,
        frequency=Frequency.SEMI_ANNUAL,
        stub_type=StubType.SHORT_FIRST,
    )
    sched_short = generate_schedule(bond_short)
    # Periods: [Mar 15 -> Jul 15], [Jul 15 -> Jan 15], [Jan 15 -> Jul 15]
    assert len(sched_short) == 3
    assert sched_short[0].accrual_start == date(2025, 3, 15)
    assert sched_short[0].accrual_end == date(2025, 7, 15)

    bond_long = Bond(
        issue_date=date(2025, 3, 15),
        maturity_date=date(2026, 7, 15),
        coupon_rate=0.06,
        frequency=Frequency.SEMI_ANNUAL,
        stub_type=StubType.LONG_FIRST,
    )
    sched_long = generate_schedule(bond_long)
    # Periods: [Mar 15 -> Jan 15], [Jan 15 -> Jul 15]
    assert len(sched_long) == 2
    assert sched_long[0].accrual_start == date(2025, 3, 15)
    assert sched_long[0].accrual_end == date(2026, 1, 15)


def test_eom_and_leap_day_schedule():
    bond = Bond(
        issue_date=date(2024, 2, 29),
        maturity_date=date(2026, 2, 28),
        coupon_rate=0.05,
        frequency=Frequency.SEMI_ANNUAL,
        eom=True,
    )
    sched = generate_schedule(bond)
    ends = [p.accrual_end for p in sched]
    assert ends == [date(2024, 8, 31), date(2025, 2, 28), date(2025, 8, 31), date(2026, 2, 28)]


def test_maturity_on_holiday_modified_following():
    # 2026-08-31 is Monday; mark it a holiday -> ModFol moves to preceding Friday 2026-08-28
    cal = HolidayCalendar(name="TEST", holidays=frozenset({date(2026, 8, 31)}))
    bond = Bond(
        issue_date=date(2025, 8, 31),
        maturity_date=date(2026, 8, 31),
        coupon_rate=0.05,
        frequency=Frequency.ANNUAL,
        bdc=BusinessDayConvention.MODIFIED_FOLLOWING,
        calendar=cal,
    )
    sched = generate_schedule(bond)
    assert sched[-1].payment_date == date(2026, 8, 28)