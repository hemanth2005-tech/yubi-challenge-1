import csv
import json
from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parent


def generate() -> None:
    bonds = [
        {"bond_id": "IN_GSEC_2030", "issue_date": "2025-01-15", "maturity_date": "2030-01-15", "coupon_rate": "0.0718", "frequency": "2", "day_count": "30/360_US", "face_value": "100.0", "ytm": "0.0695"},
        {"bond_id": "CORP_AAA_2028", "issue_date": "2024-06-30", "maturity_date": "2028-06-30", "coupon_rate": "0.0825", "frequency": "4", "day_count": "ACT/365F", "face_value": "100.0", "ytm": "0.0810"},
        {"bond_id": "EURO_2029", "issue_date": "2024-03-31", "maturity_date": "2029-03-31", "coupon_rate": "0.0550", "frequency": "1", "day_count": "30E/360", "face_value": "100.0", "ytm": "0.0580"},
        {"bond_id": "ZERO_2032", "issue_date": "2025-01-01", "maturity_date": "2032-01-01", "coupon_rate": "0.0", "frequency": "0", "day_count": "ACT/365F", "face_value": "100.0", "ytm": "0.0700"},
        {"bond_id": "NEG_YLD_2027", "issue_date": "2024-02-29", "maturity_date": "2027-02-28", "coupon_rate": "0.0150", "frequency": "2", "day_count": "ACT/ACT_ISDA", "face_value": "100.0", "ytm": "-0.0050"},
        {"bond_id": "STUB_SHORT_2028", "issue_date": "2025-03-10", "maturity_date": "2028-07-15", "coupon_rate": "0.0675", "frequency": "2", "day_count": "ACT/360", "face_value": "100.0", "ytm": "0.0710"},
    ]
    csv_path = SAMPLE_DIR / "sample_bonds.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(bonds[0].keys()))
        writer.writeheader()
        writer.writerows(bonds)

    curve = {
        "as_of": "2025-06-15",
        "continuous": True,
        "tenors": [0.25, 0.5, 1.0, 2.0, 5.0, 10.0],
        "zero_rates": [0.061, 0.063, 0.065, 0.068, 0.071, 0.074],
    }
    (SAMPLE_DIR / "sample_curve.json").write_text(json.dumps(curve, indent=2), encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated sample data in {SAMPLE_DIR}")
