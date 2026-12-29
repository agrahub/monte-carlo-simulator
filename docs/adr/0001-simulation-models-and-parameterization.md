# ARCHITECTURE DECISION RECORD (ADR)

## Document Control

| Attribute      | Details                                                              |
| -------------- | -------------------------------------------------------------------- |
| ADR ID         | ADR-0001                                                             |
| Project ID     | PRJ-006                                                              |
| Project Name   | Monte Carlo Simulator                                                |
| Decision Title | Simulation Model Scope, Parameterization, and Risk Snapshot Boundary |
| ADR Version    | 1.0.0                                                                |
| Status         | Accepted                                                             |
| Author         | Agra Yuda                                                            |
| Created Date   | 2026-12-29                                                           |
| Last Updated   | 2026-12-29                                                           |
| Supersedes     | N/A                                                                  |
| Superseded By  | N/A                                                                  |
| Related ADRs   | ADR-0002                                                             |

---

# 1. Context & Problem Statement

## 1.1. Background

`monte-carlo-simulator` is the fourth standalone quantitative finance portfolio project (`yudaworks.com`), targeting a **1–2 day** build window on a **$0** budget. A separate standalone **VaR (Value at Risk)** project is also planned in the portfolio pipeline.

## 1.2. Problem Statement

Choosing too few simulation models limits educational depth (normal GBM misses fat tails and skewness), while choosing overly complex models (block bootstrapping, stochastic volatility, multi-asset Cholesky correlation, jump-diffusion) or duplicating full VaR backtesting risks scope creep and overlap with future portfolio projects.

## 1.3. Decision Drivers

- Ship a mathematically accurate, cleanly tested v1 within 1–2 days.
- Show meaningful contrast between normal, empirical, and fat-tailed assumptions.
- Keep comparisons apples-to-apples when switching models on the same volatility $\sigma$.
- Avoid overlapping the planned standalone **VaR** project.
- Keep free-tier Streamlit Community Cloud memory and latency healthy.

---

# 2. Decision

## 2.1. Selected Decision

1. **Single-asset v1 mode** supporting any valid `yfinance` symbol (default `^JKSE`), with $S_0$ anchored from fetched market data.
2. **Three selectable simulation models:**
   - **Geometric Brownian Motion (GBM)** — default, using Itô-adjusted drift.
   - **Historical Bootstrapping** — non-parametric i.i.d. single-period resampling of historical log returns with replacement.
   - **Student-t Shocks** — parametric heavy-tailed model with $\nu$ auto-fitted via `scipy.stats.t.fit` (clamped to $\nu \ge 3.0$) and variance-scaled by $\sqrt{(\nu - 2)/\nu}$ so simulated volatility matches $\sigma$ apples-to-apples.
3. **Parameter estimation mode:** Auto-estimate from historical log returns by default; allow Manual Override ($\mu$, $\sigma$, and Student-t $\nu$) for parametric models only (disabled/hidden in Historical Bootstrapping mode).
4. **Annualization:** Default to `252` (Daily) / `52` (Weekly) / `12` (Monthly) with a user toggle for `365` (for crypto/24-7 markets).
5. **Risk boundary & exports:** Include a lightweight **end-of-horizon VaR and CVaR snapshot** (`90%` / `95%` / `99%`) relative to Initial Investment. Exclude CSV/raw-path exports and full VaR backtesting/multi-method comparison.

## 2.2. Decision Rationale

- **GBM + Bootstrap + Student-t** gives hiring managers and learners a complete three-way comparison (parametric normal vs. empirical vs. parametric fat-tailed) in ~50 lines of clean vectorized NumPy/SciPy code.
- **Clamping $\nu \ge 3.0$ and variance scaling** guarantees finite variance, prevents extreme `np.exp` overflow on long horizons, and ensures Student-t isolates tail shape rather than inflating volatility.
- **Disabling Manual Override in Bootstrap mode** avoids confusing ad-hoc shifts of empirical return arrays.
- **Deferring multi-asset portfolios, DCA, block bootstrap, and full VaR engines** protects the 1–2 day target and keeps each portfolio repo tightly scoped.

## 2.3. Alternatives Considered

| Alternative                      | Advantages                                 | Disadvantages                                                    | Reason for Selection / Rejection                                           |
| -------------------------------- | ------------------------------------------ | ---------------------------------------------------------------- | -------------------------------------------------------------------------- |
| GBM only                         | Minimal code and docs                      | Misses fat tails and skewness; less instructive                  | Rejected — Bootstrap and Student-t add high educational value at low cost. |
| Block bootstrapping              | Preserves short-term volatility clustering | Extra block-length hyperparameter and edge cases                 | Deferred to v2 backlog.                                                    |
| Multi-asset correlated portfolio | Richer portfolio realism                   | Requires correlation matrix, weights UI, and Cholesky validation | Deferred to v2 backlog to protect 1–2 day target.                          |
| Full VaR/backtesting suite       | Comprehensive risk metrics                 | Overlaps planned standalone **VaR** project                      | Rejected — kept to lightweight horizon-end snapshot.                       |
| Hypothetical manual $S_0$ mode   | Works offline without ticker               | Splits data flow and adds extra UI states                        | Rejected for v1.                                                           |

---

# 3. Consequences

## 3.1. Positive Consequences

- Clean, focused v1 achievable within 1–2 days with `>85%` test coverage.
- Apples-to-apples volatility comparison between GBM and Student-t.
- Zero overlap with the planned standalone VaR project.

## 3.2. Negative Consequences / Trade-offs

- Adding `scipy` increases environment install size slightly (acceptable because `scipy.stats.t` provides battle-tested MLE fitting and sampling).
- i.i.d. bootstrapping does not capture volatility clustering.
- Users cannot download raw simulated paths as CSV.

## 3.3. Risks & Mitigations

| Risk                                                       | Potential Impact                      | Mitigation Strategy                                 |
| ---------------------------------------------------------- | ------------------------------------- | --------------------------------------------------- |
| Short/noisy series yields MLE $\nu \le 2$                  | Infinite variance / `np.exp` overflow | Clamp $\nu \ge 3.0$ and guard `np.exp` sums.        |
| Confusion over why Manual Override hides in Bootstrap mode | UX friction                           | Show concise tooltip/info cue in `explanations.py`. |

---

# 4. Validation & Review

- Verify bit-for-bit reproducibility with fixed `np.random.default_rng(seed)`.
- Verify large-$N$ empirical log-return mean/variance convergence for GBM and variance-scaled Student-t.
- Revisit if v2 adds multi-asset correlated portfolios, DCA, or block bootstrapping.

---

# 5. References & Revision History

- Hull, J. C., _Options, Futures, and Other Derivatives_
- Glasserman, P., _Monte Carlo Methods in Financial Engineering_
- `scipy.stats.t` and NumPy `np.random.Generator` documentation

| Version | Date       | Author    | Description          |
| ------- | ---------- | --------- | -------------------- |
| 1.0.0   | 2026-12-29 | Agra Yuda | Initial accepted ADR |
