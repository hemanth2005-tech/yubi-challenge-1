from __future__ import annotations

import platform
import time
from dataclasses import dataclass
from datetime import date
from typing import Dict

import numpy as np

from src.daycount import DayCountConvention
from src.instruments import Bond, Frequency
from src.pricing import price_from_yield
from src.risk import compute_risk_metrics


@dataclass(frozen=True)
class BatchResult:
    dirty_prices: np.ndarray
    modified_durations: np.ndarray
    convexities: np.ndarray
    dv01s: np.ndarray


def price_batch_vectorized(
    face_values: np.ndarray,
    coupon_rates: np.ndarray,
    freqs: np.ndarray,
    yields: np.ndarray,
    n_periods: np.ndarray,
) -> BatchResult:
    """
    Vectorized float64 pricing & risk kernel for N regular fixed-rate/zero-coupon bonds.
    Uses a contiguous (N, K) matrix where K = max(n_periods).
    """
    face = np.asarray(face_values, dtype=np.float64)
    coupon = np.asarray(coupon_rates, dtype=np.float64)
    m = np.asarray(freqs, dtype=np.float64)
    y = np.asarray(yields, dtype=np.float64)
    n_per = np.asarray(n_periods, dtype=np.int64)

    if np.any(y <= -m):
        raise ValueError("All yields must be strictly greater than -frequency")
    if np.any(n_per <= 0):
        raise ValueError("All n_periods must be >= 1")

    max_k = int(np.max(n_per))
    # k_grid: shape (1, max_k) -> period indices 1..max_k
    k_grid = np.arange(1, max_k + 1, dtype=np.float64)[None, :]
    n_col = n_per[:, None]
    active_mask = k_grid <= n_col
    maturity_mask = k_grid == n_col

    # Cash flows: coupon every active period + principal at maturity
    c_amt = (face * coupon / m)[:, None]
    cfs = np.where(active_mask, c_amt, 0.0) + np.where(maturity_mask, face[:, None], 0.0)

    # Discounting: base = (1 + y/m), t = k / m
    base = (1.0 + y / m)[:, None]
    df = np.where(active_mask, np.power(base, -k_grid), 0.0)
    pv = cfs * df

    t_grid = k_grid / m[:, None]
    dirty = np.sum(pv, axis=1)
    mac_dur = np.sum(t_grid * pv, axis=1) / dirty
    mod_dur = mac_dur / (1.0 + y / m)

    conv_num = np.sum(t_grid * (t_grid + 1.0 / m[:, None]) * pv, axis=1)
    convexity = conv_num / (dirty * np.square(1.0 + y / m))
    dv01 = mod_dur * dirty * 1e-4

    return BatchResult(
        dirty_prices=dirty,
        modified_durations=mod_dur,
        convexities=convexity,
        dv01s=dv01,
    )


def run_benchmark(
    n_bonds: int = 100_000,
    n_single_calls: int = 500,
    seed: int = 42,
) -> Dict[str, object]:
    """Measure 100k+ vectorized throughput and single-bond p50/p95/p99 latency."""
    rng = np.random.default_rng(seed)
    face = np.full(n_bonds, 100.0, dtype=np.float64)
    coupons = rng.uniform(0.0, 0.12, size=n_bonds)
    freqs = rng.choice(np.array([1.0, 2.0, 4.0]), size=n_bonds)
    yields = rng.uniform(-0.02, 0.18, size=n_bonds)
    years = rng.integers(1, 15, size=n_bonds)
    n_periods = (years * freqs).astype(np.int64)

    # Warm-up run
    _ = price_batch_vectorized(face[:1000], coupons[:1000], freqs[:1000], yields[:1000], n_periods[:1000])

    # Timed 100k vectorized batch
    t0 = time.perf_counter()
    res = price_batch_vectorized(face, coupons, freqs, yields, n_periods)
    elapsed_batch = time.perf_counter() - t0
    throughput = n_bonds / elapsed_batch

    # Sanity check: no NaN/inf
    assert np.all(np.isfinite(res.dirty_prices))
    assert np.all(np.isfinite(res.dv01s))

    # Timed single-bond full-convention pricing + risk calls
    sample_bond = Bond(
        issue_date=date(2024, 1, 15),
        maturity_date=date(2034, 1, 15),
        coupon_rate=0.065,
        frequency=Frequency.SEMI_ANNUAL,
        day_count=DayCountConvention.THIRTY_360_US,
    )
    settlement = date(2025, 6, 10)
    latencies_us = np.empty(n_single_calls, dtype=np.float64)
    for i in range(n_single_calls):
        ytm = 0.05 + (i % 50) * 0.0005
        s0 = time.perf_counter()
        _ = price_from_yield(sample_bond, settlement, ytm)
        _ = compute_risk_metrics(sample_bond, settlement, ytm)
        latencies_us[i] = (time.perf_counter() - s0) * 1e6

    return {
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": f"{platform.system()} {platform.machine()}",
        "n_bonds": n_bonds,
        "batch_elapsed_sec": round(elapsed_batch, 4),
        "throughput_bonds_per_sec": round(throughput, 1),
        "single_calls": n_single_calls,
        "p50_us": round(float(np.percentile(latencies_us, 50)), 2),
        "p95_us": round(float(np.percentile(latencies_us, 95)), 2),
        "p99_us": round(float(np.percentile(latencies_us, 99)), 2),
    }


if __name__ == "__main__":
    stats = run_benchmark()
    print("=== Yubi Bond Pricing Engine Benchmark ===")
    for k, v in stats.items():
        print(f"  {k}: {v}")
