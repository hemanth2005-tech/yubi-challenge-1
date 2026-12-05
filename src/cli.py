from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

from data.sample.generate_sample import generate as generate_sample_data
from src.batch import run_benchmark
from src.curves import ZeroCurve
from src.daycount import DayCountConvention
from src.instruments import Bond, Frequency
from src.pricing import price_from_curve, price_from_yield, yield_from_price
from src.risk import compute_risk_metrics, demand_sensitivity_scenario

SAMPLE_DIR = Path("data/sample")


def main() -> None:
    bonds_csv = SAMPLE_DIR / "sample_bonds.csv"
    curve_json = SAMPLE_DIR / "sample_curve.json"
    if not bonds_csv.exists() or not curve_json.exists():
        generate_sample_data()

    curve_data = json.loads(curve_json.read_text(encoding="utf-8"))
    settlement = date.fromisoformat(curve_data["as_of"])
    curve = ZeroCurve.from_sequences(
        curve_data["tenors"], curve_data["zero_rates"], continuous=curve_data["continuous"]
    )

    print(f"\n=== Sample Portfolio Pricing (Settlement: {settlement}) ===")
    header = f"{'Bond ID':<16} {'Clean':>9} {'Accrued':>8} {'Dirty':>9} {'CurvePx':>9} {'ModDur':>7} {'DV01':>8} {'Elast':>7}"
    print(header)
    print("-" * len(header))

    with bonds_csv.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bond = Bond(
                bond_id=row["bond_id"],
                issue_date=date.fromisoformat(row["issue_date"]),
                maturity_date=date.fromisoformat(row["maturity_date"]),
                coupon_rate=float(row["coupon_rate"]),
                frequency=Frequency(int(row["frequency"])),
                day_count=DayCountConvention(row["day_count"]),
                face_value=float(row["face_value"]),
            )
            ytm = float(row["ytm"])
            px = price_from_yield(bond, settlement, ytm)
            cpx = price_from_curve(bond, settlement, curve)
            risk = compute_risk_metrics(bond, settlement, ytm)
            rt_y = yield_from_price(bond, settlement, px.clean_price, is_clean=True)
            assert abs(rt_y - ytm) < 1e-10, f"YTM round-trip failed for {bond.bond_id}"

            print(
                f"{bond.bond_id:<16} {px.clean_price:9.4f} {px.accrued_interest:8.4f} "
                f"{px.dirty_price:9.4f} {cpx.clean_price:9.4f} {risk.modified_duration:7.3f} "
                f"{risk.dv01:8.5f} {risk.price_semi_elasticity:7.3f}"
            )

    # Demand sensitivity sample on first bond
    demo_bond = Bond(date(2025, 1, 15), date(2030, 1, 15), 0.0718, Frequency.SEMI_ANNUAL)
    scen = demand_sensitivity_scenario(demo_bond, settlement, base_ytm=0.0695, yield_shock=0.005)
    print(
        f"\nDemand Sensitivity (+50 bps shock on IN_GSEC_2030, ed=-1.5): "
        f"Price {scen.price_pct_change*100:+.2f}% -> Demand {scen.demand_pct_change*100:+.2f}%"
    )

    print("\n=== 100k Vectorized Batch & Latency Benchmark ===")
    stats = run_benchmark(n_bonds=100_000, n_single_calls=500)
    for k, v in stats.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
