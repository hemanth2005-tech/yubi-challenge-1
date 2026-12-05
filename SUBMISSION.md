**Submission Header:** Problem 1 – High-Precision Bond Pricing Engine
**Candidate Name:** Hemanth Sai J
**Institution & Roll Identifier:** VIT-AP University | 23BCE9266
**GitHub Repository Link:** https://github.com/hemanth2005-tech/yubi-challenge-1
**Target Commit Hash:** Submitted HEAD commit SHA (see submission form)

## 1. Problem Definition
Institutional fixed-income desks require deterministic, low-latency valuation and risk analytics across heterogeneous bond term sheets. Pricing errors typically originate in date mechanics—day-count conventions, business-day adjustments, stubs, and leap years—rather than discounting formulas. This engine solves end-to-end bond valuation (clean/dirty price, accrued interest, zero-curve discounting, YTM solving), analytical risk (duration, convexity, DV01), and batch throughput (100k+ bonds) while generalizing to unseen term sheets without hardcoded tables.

*Explicit Assumption (Price Elasticity of Demand):* Because fixed income uses yield elasticity of price while microeconomics defines demand elasticity, the engine reports both: (a) price semi-elasticity to yield ($\frac{dP/P}{dy} = -D_{\text{mod}}$) and point yield elasticity ($-y \cdot D_{\text{mod}}$), plus (b) a constant-elasticity demand scenario $Q(P) = Q_0 (P/P_0)^{\varepsilon_d}$ mapping yield shocks to demand shifts.

## 2. Solution Approach with Use Case
**User Flow:**
1. Define immutable `Bond` term sheets (CSV, JSON, or API payload) with conventions and holiday calendars.
2. Generate cash-flow schedules backward from maturity with short/long first stubs and EOM rules.
3. Compute accrued interest and price off either YTM or a `ZeroCurve`, or invert clean/dirty price to YTM.
4. Extract analytical risk metrics, elasticity, and demand-shock outputs.
5. Run 100k+ bond portfolios through the vectorized NumPy batch kernel.

**Key Trade-Off:** We chose a `float64` vectorized core verified against a 28-digit `Decimal` reference test (`< 1e-9` parity) rather than `Decimal` everywhere, gaining >50x throughput while keeping rounding error 9 orders of magnitude below 1 bps.

## 3. User Interface Design
- **CLI (`src/cli.py`):** Single-command runner (`make run` or `python -m src.cli`) that executes sample portfolio pricing, zero-curve valuation, demand sensitivity, and the 100k benchmark.
- **REST API (`src/api.py`):** Thin FastAPI layer exposing `/health`, `/price`, and `/ytm` with Pydantic validation and structured HTTP 400 errors.

## 4. System Architecture & Technical Approach
Modular pipeline: `calendar.py` → `instruments.py` → `schedule.py` → `daycount.py` → `curves.py` / `pricing.py` → `risk.py` → `batch.py`.
- **Day Counts:** Exact implementations of `30/360_US`, `30E/360`, `ACT/360`, `ACT/365F`, and `ACT/ACT_ISDA`.
- **Pricing & Risk:** Periodic discounting $P_{\text{dirty}} = \sum CF_i (1+y/m)^{-mt_i}$, linear zero-rate interpolation with continuous discounting $DF(t)=e^{-r(t)t}$, and analytical Macaulay/Modified duration, convexity, and DV01.
- **YTM Solver:** Safeguarded Newton-Raphson with bracketed bisection fallback (`tol=1e-12`), plus closed-form fast path for zero-coupon bonds.
- **Data Structures:** Frozen dataclasses for immutability and thread-safety; contiguous `(N, K)` `float64` NumPy arrays for SIMD-accelerated batch pricing.

## 5. Invariants, Concurrency & Edge Conditions
Verified via 17 automated tests (unit, Hypothesis property-based, and 100k stress tests):
- Monotonicity ($P(y+\Delta y) < P(y)$), par-on-coupon-date ($P_{\text{clean}} = 100$ when $y=c$), `clean + accrued == dirty`, cash-flow conservation, convexity $> 0$, zero-coupon closed-form parity, analytical vs. finite-difference DV01 parity (`< 1e-5`), YTM round-trip error `< 1e-10`, and bit-identical determinism.
- **Concurrency:** Stateless pure functions over frozen dataclasses eliminate shared mutable state.
- **Edge Cases:** Negative yields ($y > -m$), maturity before settlement, leap-day schedules (`2024-02-29`), maturity on holidays, and short/long first stubs.

## 6. Empirical Benchmarks & Performance Metrics
*Environment:* Python 3.14.6, NumPy 2.5.5, Windows AMD64 (Docker container pinned to `python:3.12.8-slim`).
*Workload:* 100,000 randomized bonds (1–15y maturities, annual/semi/quarterly, yields $-2\%$ to $+18\%$) and 500 single-bond full-convention pricing + risk calls.
- **100k Batch Runtime:** `0.1902 s`
- **Batch Throughput:** `525,733.1 bonds/sec` (zero NaNs/Infs)
- **Single-Bond Latency:** `p50 = 135.80 µs`, `p95 = 143.01 µs`, `p99 = 154.23 µs`

## 7. Trade-Off Analysis & Scalability Limits
- **Trade-Off:** The `(N, K)` dense matrix wastes memory when a few 30-year monthly bonds ($K=360$) are batched with 1-year bonds, trading memory for branchless SIMD speed.
- **10× Scale Bottlenecks (1M+ bonds):** (1) Peak RAM allocation for `(1M, K)` dense arrays causes L3 cache thrashing; (2) Python date-schedule generation is single-threaded and GIL-bound.
- **Remediation:** Process batches in cache-friendly chunks (e.g., 50k rows), bucket bonds by maturity/frequency to minimize padding, and compile schedule/YTM kernels in Rust/Cython or Numba with multi-core parallelism.

## 8. AI Assistance Audit Log (Mandatory)
- **Tools Used:** Gemini (architecture, modular Python implementation, test scaffolding).
- **Bug Caught & Fixed:** The AI-generated YTM solver initialized the lower bracket at `low = -m + 1e-6`. During Hypothesis property testing on a 12-year quarterly bond ($m=4, mt=48$), evaluating `(1 + y/m)**(-48)` overflowed IEEE-754 `float64` (`OverflowError`). *Fix:* Changed initial lower bound to `-0.25` with dynamic downward expansion and guarded `f_and_df` against `OverflowError` (treating overflow as $+\infty$, confirming a valid lower bracket).



