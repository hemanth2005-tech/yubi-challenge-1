import numpy as np
from src.batch import price_batch_vectorized


def test_stress_100k_random_bonds():
    """Stress test: 100,000 random bonds produce no NaN/inf, no exceptions, and are deterministic."""
    rng = np.random.default_rng(12345)
    n = 100_000
    face = rng.uniform(50.0, 1000.0, size=n)
    coupons = rng.uniform(0.0, 0.15, size=n)
    freqs = rng.choice(np.array([1.0, 2.0, 4.0]), size=n)
    yields = rng.uniform(-0.03, 0.25, size=n)
    years = rng.integers(1, 20, size=n)
    n_periods = (years * freqs).astype(np.int64)

    r1 = price_batch_vectorized(face, coupons, freqs, yields, n_periods)
    r2 = price_batch_vectorized(face, coupons, freqs, yields, n_periods)

    assert np.all(np.isfinite(r1.dirty_prices))
    assert np.all(r1.dirty_prices > 0.0)
    assert np.all(np.isfinite(r1.modified_durations))
    assert np.all(r1.convexities > 0.0)
    assert np.all(np.isfinite(r1.dv01s))
    # Bit-identical determinism
    assert np.array_equal(r1.dirty_prices, r2.dirty_prices)
