# Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine

Deterministic, high-throughput fixed-income pricing and risk engine supporting standard term-sheet conventions, zero-curve discounting, safeguarded YTM solving, analytical risk/elasticity metrics, and vectorized 100k+ bond batch pricing.

## One-Command Execution

**Local (Python 3.12+):**
```bash
make run
python -m pytest -v && python -m src.cli
docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000
[CLI / FastAPI]
      |
      v
[instruments.py] ---> [calendar.py] ---> [schedule.py] ---> [daycount.py]
                                               |
                                               v
                      [curves.py] -------> [pricing.py] <---> [risk.py]
                                               |
                                               v
                                           [batch.py] (Vectorized NumPy 100k+ kernel)
@'
# Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine

Deterministic, high-throughput fixed-income pricing and risk engine supporting standard term-sheet conventions, zero-curve discounting, safeguarded YTM solving, analytical risk/elasticity metrics, and vectorized 100k+ bond batch pricing.

## One-Command Execution

Local (Python 3.12+):
    make run
    # or without make:
    python -m pytest -v && python -m src.cli

Docker (pinned Python 3.12.8):
    docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine

Optional REST API:
    python -m uvicorn src.api:app --host 0.0.0.0 --port 8000

## Architecture Flow

    [CLI / FastAPI]
          |
          v
    [instruments.py] ---> [calendar.py] ---> [schedule.py] ---> [daycount.py]
                                                   |
                                                   v
                          [curves.py] -------> [pricing.py] <---> [risk.py]
                                                   |
                                                   v
                                               [batch.py] (Vectorized NumPy 100k+ kernel)

## Modules
- src/daycount.py: 30/360 US, 30E/360, ACT/360, ACT/365F, ACT/ACT ISDA
- src/calendar.py: Pluggable holiday calendar, Following / Modified Following / Preceding, EOM
- src/schedule.py: Backward schedule generation from maturity, short/long first stubs
- src/instruments.py: Immutable Bond dataclass with strict validation
- src/curves.py: ZeroCurve with linear zero-rate interpolation and discount factors
- src/pricing.py: Accrued interest, dirty/clean pricing (yield & curve), safeguarded Newton-Bisection YTM solver
- src/risk.py: Macaulay/Modified duration, convexity, analytical & FD DV01, yield elasticity & demand sensitivity
- src/batch.py: Contiguous (N, K) float64 NumPy engine + throughput/latency benchmark
