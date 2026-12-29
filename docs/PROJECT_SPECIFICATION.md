# PROJECT SPECIFICATION DOCUMENT (PSD)

> **Document purpose:** Define the project's purpose, requirements, scope, design, implementation approach, and verification criteria in a centralized document.
>
> **Standard reference:** ISO/IEC/IEEE 29148:2018 — Requirements Engineering.
>
> **Document status:** Approved

---

## Document Control

| Attribute        | Details                                          |
| ---------------- | ------------------------------------------------ |
| Project Name     | Monte Carlo Simulator                            |
| Project ID       | PRJ-006                                          |
| Document Version | 1.0.0                                            |
| Document Status  | Approved                                         |
| Author           | Agra Yuda                                        |
| Created Date     | 2026-12-29                                       |
| Last Updated     | 2026-12-29                                       |
| Project Type     | Software (Python Library + Web Application)      |
| Repository       | https://github.com/agrahub/monte-carlo-simulator |
| License          | MIT                                              |

---

# 1. Project Overview

## 1.1. Project Description

Monte Carlo Simulator is a standalone, modular Python simulation library decoupled from an interactive Streamlit + Plotly web dashboard. It retrieves historical price data for a single asset via `yfinance` (individual stocks, equity indices such as `^JKSE` and `^GSPC`, ETFs, FX pairs, or crypto) and runs vectorized Monte Carlo simulations to model distributions of possible future value paths. Users can select among three simulation models (**Geometric Brownian Motion** default, **Historical Bootstrapping**, and **variance-scaled Student-t shocks**) and choose between **auto-estimated** (default) and **manual override** drift/volatility parameters. The dashboard visualizes percentile fan charts, capped sample trajectories, terminal-value histograms, goal probabilities, path max drawdown, and a lightweight horizon-end VaR/CVaR snapshot—using the standardized `(Date index, ticker columns)` returns-table convention so it can later plug into an aggregate portfolio/risk dashboard.

## 1.2. Background & Motivation

Built as the fourth standalone quantitative finance portfolio project (following _Returns Volatility Dashboard_ at `volda.yudaworks.com`, _Correlation Heatmap_ at `corrheat.yudaworks.com`, and _Beta & CAPM Regression_ at `betacap.yudaworks.com`). It deepens both Quant Developer engineering (vectorized simulation, RNG reproducibility, rigorous unit testing) and Quant Research intuition (stochastic processes, Itô drift adjustment, fat tails vs. normal assumptions, and path-dependent drawdown risk).

## 1.3. Problem Statement

Historical volatility and average returns summarize the past, and single-point forecasts hide uncertainty. Neither shows investors or learners the full range of plausible future outcomes or path-dependent drawdown risk over a chosen holding period. Retail projection calculators often display an opaque forecast curve without revealing model assumptions, drift/volatility inputs, random-seed reproducibility, or real-world limitations such as fat tails.

## 1.4. Objectives

- Master stochastic asset-path simulation: Geometric Brownian Motion (GBM) with Itô drift adjustment ($\mu - \frac{1}{2}\sigma^2$), i.i.d. Historical Bootstrapping, variance-scaled Student-t shocks, RNG reproducibility, percentile bands, and path-risk metrics.
- Retrieve and clean single-asset historical price series across stocks, equity indices (`^JKSE`, `^GSPC`), ETFs, FX, and crypto via `yfinance` using the standardized `(Date index, ticker columns)` contract.
- Build a reusable, vectorized, UI-free Python simulation package decoupled from Streamlit and Plotly.
- Deploy a polished, beginner-friendly Streamlit + Plotly dashboard at `https://mcsim.yudaworks.com` with progressive-disclosure educational aids (`explanations.py`).
- Achieve `>85%` automated `pytest` coverage on core modules with zero live network calls in unit tests, and publish `docs/methodology.md`.

## 1.5. Expected Outcomes

- Standalone GitHub repository (`monte-carlo-simulator`).
- Modular Python package (`src/monte_carlo_simulator/`) + `pytest` suite (`>85%` coverage).
- Live Streamlit Community Cloud dashboard behind Cloudflare at `https://mcsim.yudaworks.com`.
- Complete documentation set (`README.md`, `PSD`, `PCS`, `AGENTS.md`, `ADR-0001`, `ADR-0002`, and `docs/methodology.md`).

---

# 2. Scope & Boundaries

## 2.1. Project Scope

### In Scope (v1)

- **Single-asset historical price input** via `yfinance` (default: `^JKSE`; accepts stocks, indices, ETFs, FX, crypto).
- **Separate Start Date and End Date selectors** (default: 3-year lookback ending today).
- **Return frequency dropdown:** `Daily` (default), `Weekly`, `Monthly`.
- **Annualization factor:** Defaults to `252` (Daily), `52` (Weekly), `12` (Monthly) with a user toggle for `365` (for crypto / 24-7 markets).
- **Price basis selector:** `Adj Close` (default) vs. raw `Close`.
- **User-selectable simulation models:**
  - **GBM** (default): Parametric log-normal path simulation with Itô drift adjustment.
  - **Historical Bootstrapping:** Non-parametric i.i.d. single-period resampling of historical log returns with replacement.
  - **Student-t Shocks:** Parametric simulation using variance-scaled Student-t innovations ($\nu$ auto-fitted via MLE clamped to $\nu \ge 3.0$; editable in Manual Override mode).
- **Parameter estimation mode:** **Auto-Estimate** (default) vs. **Manual Override** (annualized $\mu$, $\sigma$, and Student-t $\nu$; disabled/hidden for Historical Bootstrapping). Starting price $S_0$ always anchors from the fetched `yfinance` ticker.
- **Configurable simulation controls:**
  - Forecast horizon (default: 1 year — `252` trading days / `52` weeks / `12` months; scales cleanly with selected frequency and annualization factor).
  - Simulated path count (default: `1,000`; max: `10,000`).
  - Overlaid sample trajectories on fan chart (default: `25`; max: `100`).
  - Initial investment (default: `10,000`, primary display unit: **Simulated Portfolio Value** with underlying asset price in hover/secondary caption).
  - Optional target value / return threshold.
  - Optional fixed RNG seed (`np.random.Generator`) for bit-for-bit reproducible runs.
  - VaR / CVaR confidence level selector (`90%`, `95%` default, `99%`).
- **Visualizations:**
  - Interactive Plotly **Percentile Fan Chart** (P5, P25, P50/median, P75, P95 bands + capped sample paths + initial investment baseline).
  - Interactive Plotly **Terminal Distribution Histogram** (vertical markers for initial investment, median, mean, VaR threshold, and optional target).
- **KPI Summary & Risk Snapshot:**
  - Mean and median terminal value (emphasizing median to mitigate log-normal skew confusion), plus P5–P95 range.
  - Probability of profit and probability of reaching the optional target.
  - Path-risk summary: median and 95th-percentile maximum drawdown across simulated paths.
  - Lightweight **end-of-horizon VaR and CVaR (Expected Shortfall)** loss relative to initial investment (positive loss amount + `%`).
- **Progressive-Disclosure Educational Aids:** Sidebar and KPI tooltips, collapsible chart guides, plain-English summary captions (`explanations.py`), and a Glossary & Methodology tab.
- **Caching:** `@st.cache_data(ttl=3600)` for `yfinance` fetches.

### Out of Scope (v1)

- **CSV or raw simulated-path data exports.**
- Dedicated portfolio VaR engine, multi-method VaR comparison, rolling/historical VaR, or VaR backtesting (reserved for the planned standalone **VaR** project).
- Multi-asset correlated portfolio simulation (v2 backlog).
- Recurring contributions / DCA schedules (v2 backlog).
- Pure hypothetical / no-ticker manual $S_0$ mode.
- Block bootstrapping (deferred to v2 if needed).
- Options pricing (Black-Scholes, Greeks, exotics), stochastic volatility (Heston, GARCH), and jump-diffusion (Merton, v2 backlog).
- Machine learning price forecasting, investment advice, trade signals, or live trading/streaming.
- User accounts, authentication, or persistent server-side databases.
- Merging into previous repositories or extracting a shared cross-project core library yet.

## 2.2. Intended Users / Stakeholders

| Stakeholder                            | Role                      | Expectations / Interests                                                                                              |
| -------------------------------------- | ------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Agra Yuda                              | Project Owner / Developer | Master Monte Carlo simulation mechanics and ship a clean, well-tested portfolio app in 1–2 days.                      |
| Technical Recruiters / Hiring Managers | Primary Evaluator         | Vectorized, decoupled architecture, statistical rigor, `>85%` test coverage, live demo URL, honest model limitations. |
| Quant Beginners / Retail Investors     | Secondary User            | Intuitive fan charts, clear median vs. mean explanations, plain-English probability and downside-risk readouts.       |

## 2.3. Use Cases / Applications

- **Index / Stock Outcome Exploration:** Inspect plausible 1-year outcome ranges for `^JKSE`, `^GSPC`, `BBCA.JK`, `AAPL`, FX pairs, or crypto (`BTC-USD` with `365` toggle).
- **Model Tail-Risk Comparison:** Switch between GBM, Historical Bootstrapping, and Student-t on the exact same ticker/seed to observe how fat tails shift P5, VaR/CVaR, and max drawdown.
- **Scenario Stress-Testing:** Toggle Manual Override to test custom drift ($\mu$), volatility ($\sigma$), and Student-t degrees of freedom ($\nu$) without relying on historical returns.
- **Reproducible Demos & Programmatic Reuse:** Use a fixed RNG seed for deterministic demos, or import `data.py`, `models.py`, and `metrics.py` directly in Python scripts/notebooks without Streamlit.

---

# 3. Requirements Specification

## 3.1. Functional Requirements

| ID     | Requirement                                                                                                                                                                                                                                                                                                                                            | Priority | Verification Method |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | ------------------- |
| FR-001 | The system shall fetch historical OHLCV data for a single user-selected ticker (default: `^JKSE`) via `yfinance` for separate configurable Start and End Dates (default: 3-year lookback ending today) and return currency metadata when available.                                                                                                    | High     | Test                |
| FR-002 | The system shall allow selecting Frequency (`Daily` default, `Weekly`, `Monthly`), Price Basis (`Adj Close` default, `Close`), and an Annualization Factor (`252`/`52`/`12` default, with a `365` toggle for daily data), outputting aligned log returns in a standardized `DataFrame` (`DatetimeIndex` named `Date`, one numeric column).             | High     | Test                |
| FR-003 | The system shall auto-estimate annualized drift ($\mu$, reporting both log-return mean $m \cdot N$ and Itô-adjusted drift $\mu = m \cdot N + \frac{1}{2}\sigma^2$), annualized volatility ($\sigma$), and Student-t degrees of freedom ($\nu$ via MLE clamped to $\nu \ge 3.0$) from historical log returns.                                           | High     | Test                |
| FR-004 | The system shall provide an Auto-Estimate (default) vs. Manual Override mode allowing custom annualized $\mu$, $\sigma$, and Student-t $\nu$ ($\nu \ge 3.0$) for parametric models, and shall disable/hide Manual Override when Historical Bootstrapping is selected.                                                                                  | High     | Test                |
| FR-005 | The system shall simulate vectorized future asset paths using the selected model (**GBM** default, **i.i.d. Historical Bootstrapping**, or **variance-scaled Student-t** with scaling factor $\sqrt{(\nu - 2)/\nu}$), anchored to the latest fetched price $S_0$, over the configured forecast horizon and path count (`1`–`10,000`, default `1,000`). | High     | Test                |
| FR-006 | The system shall accept an optional integer RNG seed passed to `numpy.random.default_rng(seed)` so identical inputs and seeds yield bit-for-bit identical simulated paths.                                                                                                                                                                             | High     | Test                |
| FR-007 | The system shall scale simulated asset paths to **Simulated Portfolio Value** using the configured Initial Investment (default `10,000`) while preserving underlying price values for hover/caption display.                                                                                                                                           | High     | Test                |
| FR-008 | The system shall compute horizon percentile paths (P5, P25, P50, P75, P95), mean and median terminal value, probability of profit ($V_T > V_0$), probability of reaching an optional target value/return, and path maximum drawdown statistics (median and 95th percentile).                                                                           | High     | Test                |
| FR-009 | The system shall compute lightweight **end-of-horizon VaR and CVaR (Expected Shortfall)** loss relative to Initial Investment at the selected confidence level (`90%`, `95%` default, `99%`), expressed as both positive loss amount and percentage.                                                                                                   | High     | Test                |
| FR-010 | The dashboard shall render dark- and light-mode safe Plotly charts: (a) Percentile Fan Chart with capped sample trajectory overlays (default `25`, max `100`) and initial baseline, and (b) Terminal Distribution Histogram with initial, mean, median, VaR, and optional target markers.                                                              | High     | Inspection          |
| FR-011 | The dashboard shall provide progressive-disclosure educational aids via `explanations.py` (sidebar/KPI tooltips, collapsible chart guides, plain-English summary captions emphasizing median vs. mean skew, and a Glossary & Methodology tab documenting model assumptions and limitations).                                                           | High     | Inspection          |
| FR-012 | The system shall gracefully validate inputs and handle invalid tickers, empty/short date ranges, non-positive prices, missing values, zero-volatility series, extreme Student-t fits, and `yfinance` errors with clear user-facing messages rather than raw tracebacks, and cache fetches via `@st.cache_data(ttl=3600)`.                              | High     | Test                |

## 3.2. Non-Functional Requirements

| ID      | Category                  | Requirement                                                                                                                                                                                                                                                                                      | Verification Method |
| ------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------- |
| NFR-001 | Maintainability           | Core modules (`data.py`, `models.py`, `metrics.py`, `explanations.py`) shall contain zero `streamlit` or `plotly` imports.                                                                                                                                                                       | Inspection          |
| NFR-002 | Accuracy                  | Log returns, parameter estimates, Itô drift adjustment, Student-t variance scaling, percentiles, probabilities, max drawdown, and VaR/CVaR shall match independent references within tolerance (`1e-9` for deterministic formulas; statistical tolerance for large-$N$ Monte Carlo convergence). | Test                |
| NFR-003 | Quality / Coverage        | Automated `pytest` suite shall achieve `>85%` line coverage on `src/monte_carlo_simulator/` calculation modules with zero live network calls.                                                                                                                                                    | Test                |
| NFR-004 | Code Quality              | Codebase shall pass `ruff check`, `ruff format --check`, and `pyright` (`standard`, `pythonVersion = "3.12"`), enforced via mandatory `pre-commit` hooks.                                                                                                                                        | Inspection          |
| NFR-005 | Performance               | Simulations shall be vectorized in NumPy, path counts capped at `10,000`, plotted sample paths capped at `100`, and model/seed/horizon toggles shall reuse cached `yfinance` price data.                                                                                                         | Inspection          |
| NFR-006 | Cost                      | Total infrastructure, API, library, and hosting cost shall be $0 using open-source and free-tier services.                                                                                                                                                                                       | Review              |
| NFR-007 | Usability / Accessibility | Plotly annotations shall use translucent neutral fills (`rgba(128,128,128,0.12)`) readable in both light and dark modes, pairing colors with explicit labels/markers.                                                                                                                            | Inspection          |

## 3.3. Technical / System Requirements

| ID      | Requirement    | Specification                                                                                                                                      |
| ------- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| SYS-001 | Python Runtime | `requires-python = ">=3.12"` in `pyproject.toml` (local dev: Python 3.14; no forced `.python-version` pin).                                        |
| SYS-002 | Package Layout | `src/` layout built with `hatchling` and managed exclusively with `uv` (`pyproject.toml` + `uv.lock`); importable package `monte_carlo_simulator`. |
| SYS-003 | Local Hardware | Windows PC — 8th Gen Intel Core i7-8750H (12 CPUs, ~2.20 GHz), 24 GB RAM, NVIDIA GeForce GTX 1050 (4 GB VRAM).                                     |

## 3.4. Interface Requirements

- **User Interface:** Streamlit web app with sidebar controls, KPI cards, main interactive visualization tabs (Simulation Overview, Terminal Distribution, Glossary & Methodology), collapsible chart guides, and clear error/warning banners.
- **Software / Library API:** Pure Python functions accepting `pandas.DataFrame`/`Series`, `numpy.ndarray`, and typed scalars, returning frozen dataclasses or NumPy/Pandas objects.
- **External API:** `yfinance` historical market data endpoints (read-only, no API key).

## 3.5. Data Requirements

- **Inputs:** Ticker (`str`, default `"^JKSE"`), `start_date` / `end_date` (`datetime.date`), frequency (`"D" | "W" | "M"`), price basis (`"Adj Close" | "Close"`), `use_365_days` (`bool`, default `False`), simulation model (`"gbm" | "bootstrap" | "student_t"`), parameter mode (`"auto" | "manual"`), manual `mu`, `sigma`, `nu`, `horizon_steps` (`int >= 1`), `n_paths` (`1 <= n <= 10_000`), `n_sample_paths` (`0 <= k <= 100`), `initial_investment` (`float > 0`), optional `target_value` (`float > 0`), optional `seed` (`int | None`), `confidence_level` (`0.90 | 0.95 | 0.99`).
- **Standardized Returns Contract:** `pandas.DataFrame` with sorted, timezone-naive `DatetimeIndex` named `Date` and one numeric column named after the ticker.
- **Validation:** Reject empty ticker strings, `start_date >= end_date`, non-positive prices when computing log returns, insufficient history (`< 2` returns), negative volatility, Student-t $\nu < 3.0$, non-positive initial investment, or out-of-range path counts.

---

# 4. Proposed Solution & Design

## 4.1. Solution Overview

A six-module architecture separates market data loading (`data.py`), stochastic simulation models (`models.py`), outcome/risk metrics (`metrics.py`), Plotly visualization builders (`charts.py`), educational copy (`explanations.py`), and Streamlit UI orchestration (`app.py`).

## 4.2. System Architecture

```mermaid
flowchart LR
    U["User / Browser"] --> UI["app.py (Streamlit UI)"]
    UI --> CACHE["Streamlit Cache (ttl=3600s)"]
    CACHE --> DATA["data.py (yfinance, Resampling, Log Returns)"]
    DATA --> YF[("yfinance API")]
    DATA --> MOD["models.py (Param Estimation, GBM / Bootstrap / Student-t)"]
    MOD --> MET["metrics.py (Percentiles, Probabilities, Drawdown, VaR/CVaR)"]
    MOD --> CHARTS["charts.py (Plotly Fan Chart & Histogram)"]
    MET --> CHARTS
    EXP["explanations.py (Tooltips, Guides & Plain-English Copy)"] --> UI
    CHARTS --> UI
    MET --> UI
```

## 4.3. Component Breakdown

| Component                                   | Description                    | Responsibility                                                                                                                                                                                         |
| ------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `src/monte_carlo_simulator/data.py`         | Data loader & returns contract | Fetch single-asset prices & currency metadata via `yfinance`; normalize `MultiIndex` columns; resample D/W/M; compute log returns into `(Date, ticker)` DataFrame.                                     |
| `src/monte_carlo_simulator/models.py`       | Stochastic simulation engine   | Estimate historical $\mu$, $\sigma$, and MLE $\nu$ (clamped $\ge 3.0$); generate vectorized paths for GBM, i.i.d. Historical Bootstrapping, and variance-scaled Student-t using `np.random.Generator`. |
| `src/monte_carlo_simulator/metrics.py`      | Risk & summary analytics       | Compute P5/P25/P50/P75/P95 path percentiles, mean/median terminal value, prob. of profit & target, path max drawdown (median & P95), and horizon-end VaR/CVaR snapshot.                                |
| `src/monte_carlo_simulator/charts.py`       | Plotly figure builders         | Build dark/light-safe Percentile Fan Chart (with capped sample paths) and Terminal Distribution Histogram (with labeled vertical markers).                                                             |
| `src/monte_carlo_simulator/explanations.py` | Educational copy module        | Tooltips, collapsible chart guides, plain-English summary captions, skew notes, model-limitation callouts, and Glossary & Methodology content.                                                         |
| `src/monte_carlo_simulator/app.py`          | Streamlit UI layer             | Sidebar controls, `@st.cache_data(ttl=3600)` wrappers, KPI cards, tabbed views, and graceful error/warning banners.                                                                                    |

## 4.4. Workflow / Operational Flow

1. User enters a ticker (default `^JKSE`), Start/End Dates, frequency, price basis, and optional `365`-day toggle.
2. `app.py` calls cached `data.py` to fetch/clean prices, extract $S_0$ and currency code, and compute log returns.
3. User chooses simulation model (**GBM** default / **Historical Bootstrapping** / **Student-t**), Auto-Estimate or Manual Override, horizon, path count, initial investment, optional target, RNG seed, and confidence level.
4. `models.py` estimates parameters (if auto), runs vectorized path simulation via `np.random.default_rng(seed)`, and scales paths to **Simulated Portfolio Value**.
5. `metrics.py` summarizes percentiles, probabilities, max drawdown, and horizon-end VaR/CVaR.
6. `charts.py` builds Plotly figures; `explanations.py` formats plain-English captions; `app.py` renders the dashboard.

## 4.5. Design Decisions

| ID     | Decision                                                                                                              | Rationale                                                                                                                                                                      | Alternatives Considered                                                |
| ------ | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| DD-001 | Include GBM (default) + i.i.d. Historical Bootstrap + variance-scaled Student-t ($\nu \ge 3.0$) in v1                 | Demonstrates parametric normal, non-parametric empirical, and fat-tailed parametric modeling within a 1–2 day scope while keeping volatility apples-to-apples. (See ADR-0001.) | GBM only; block bootstrap; jump-diffusion (Merton).                    |
| DD-002 | Disable Manual Override for Historical Bootstrapping; anchor $S_0$ from `yfinance`                                    | Bootstrap draws directly from historical returns rather than $(\mu, \sigma)$, and anchoring $S_0$ keeps one clean data pipeline. (See ADR-0001.)                               | Synthetic shift of bootstrap returns; no-ticker hypothetical mode.     |
| DD-003 | Keep VaR/CVaR strictly as a lightweight end-of-horizon loss snapshot; exclude CSV export                              | Delivers immediate risk intuition without overlapping the planned standalone **VaR** project or adding export clutter.                                                         | Full multi-method VaR/backtesting suite; CSV download buttons.         |
| DD-004 | Progressive-disclosure educational aids + dark/light-safe Plotly styling + capped 100 sample paths                    | Serves both beginners and hiring managers cleanly in light and dark Streamlit themes without browser rendering lag. (See ADR-0002.)                                            | Rendering all simulated paths; hardcoded white annotation backgrounds. |
| DD-005 | `requires-python = ">=3.12"` (no `.python-version` pin), `uv`, `hatchling`, `ruff`, `pyright`, mandatory `pre-commit` | Matches author's prior quant repos and keeps local Python 3.14 compatible with Streamlit Community Cloud.                                                                      | Forced `.python-version` pin; unpinned `venv`.                         |

---

# 5. Technology Stack & Resources

## 5.1. Software & Development Tools

| Technology / Tool                 | Version                | Purpose                                                           |
| --------------------------------- | ---------------------- | ----------------------------------------------------------------- |
| Python                            | `>=3.12` (local: 3.14) | Core language                                                     |
| `uv` / `hatchling`                | Latest compatible      | Environment, build backend, and lockfile management               |
| `numpy`                           | Latest compatible      | Vectorized simulation via `np.random.Generator`                   |
| `pandas`                          | Latest compatible      | Time-series alignment, resampling, standardized returns contract  |
| `scipy`                           | Latest compatible      | Student-t MLE fitting (`scipy.stats.t`) and distribution sampling |
| `yfinance`                        | Latest compatible      | Historical price series & currency metadata retrieval             |
| `plotly`                          | Latest compatible      | Interactive fan chart and terminal distribution histogram         |
| `streamlit`                       | Latest compatible      | Web dashboard UI                                                  |
| `pytest` / `pytest-cov`           | Latest compatible      | Unit testing and coverage reporting                               |
| `ruff` / `pyright` / `pre-commit` | Latest compatible      | Linting, formatting, static type checking, mandatory commit hooks |

## 5.2. Hardware / Physical Components

N/A (software-only project; developed on Windows PC — 8th Gen Intel Core i7-8750H, 24 GB RAM, NVIDIA GeForce GTX 1050 4 GB VRAM).

## 5.3. Datasets / External Resources

| Resource           | Source                       | Purpose                                                                    | License / Access                |
| ------------------ | ---------------------------- | -------------------------------------------------------------------------- | ------------------------------- |
| Asset Price Series | Yahoo Finance via `yfinance` | Single-asset historical OHLCV (`^JKSE`, `^GSPC`, stocks, ETFs, FX, crypto) | Free public access (no API key) |

## 5.4. Development Environment

Windows PC, VS Code, Google Antigravity, `uv`, Git/GitHub (`https://github.com/agrahub/monte-carlo-simulator`), Cloudflare (`mcsim.yudaworks.com`).

---

# 6. Implementation Plan

## 6.1. Development Methodology

Iterative, test-first development targeting a 1–2 day turnaround: repo scaffolding → data & simulation engine → metrics & unit tests → educational copy & Plotly charts → Streamlit UI → verification & deployment.

## 6.2. Development Phases

| Phase                     | Description                                                   | Deliverable                             | Status      |
| ------------------------- | ------------------------------------------------------------- | --------------------------------------- | ----------- |
| 1. Planning               | Brief analysis, discovery interview, Phase 3 approval         | Approved Project Definition Summary     | Completed   |
| 2. Documentation          | Generate PSD, PCS, README, AGENTS.md, ADRs, methodology.md    | Initial project doc suite               | In Progress |
| 3. Repository Init        | Scaffold `src/` layout, `uv`, `ruff`, `pyright`, `pre-commit` | Ready-to-code repo skeleton             | Not Started |
| 4. Core Engine            | Implement `data.py`, `models.py`, and `metrics.py`            | Decoupled tested simulation library     | Not Started |
| 5. UI & Education         | Implement `explanations.py`, `charts.py`, `app.py`            | Working interactive Streamlit dashboard | Not Started |
| 6. Testing & Verification | `>85%` `pytest` coverage, `ruff`/`pyright`, edge-case checks  | Verified codebase & test report         | Not Started |
| 7. Deployment             | Deploy to Streamlit Community Cloud + `mcsim.yudaworks.com`   | Live HTTPS URL + updated README         | Not Started |

## 6.3. Implementation Details

Core mathematical formulas are documented cleanly in `docs/methodology.md`:

- **Log returns:** $r_t = \ln(P_t / P_{t-1})$
- **Annualized estimates:** volatility $\hat{\sigma} = s_r \sqrt{N}$, log-return mean $m_{\text{ann}} = \bar{r} N$, Itô-adjusted drift $\hat{\mu} = m_{\text{ann}} + \frac{1}{2}\hat{\sigma}^2$
- **GBM step:** $S_{t+\Delta t} = S_t \exp\bigl((\mu - \frac{1}{2}\sigma^2)\Delta t + \sigma \sqrt{\Delta t}\, Z\bigr)$, $Z \sim \mathcal{N}(0, 1)$
- **Student-t scaled shock:** $Z_t = T_\nu \sqrt{(\nu - 2)/\nu}$ with $\nu \ge 3.0$
- **Horizon-end VaR / CVaR:** loss $L = V_0 - V_T$ at quantile $c \in \{0.90, 0.95, 0.99\}$

## 6.4. Project Structure

```text
monte-carlo-simulator/
├── src/
│   └── monte_carlo_simulator/
│       ├── __init__.py
│       ├── data.py
│       ├── models.py
│       ├── metrics.py
│       ├── charts.py
│       ├── explanations.py
│       └── app.py
├── tests/
│   ├── conftest.py
│   ├── test_data.py
│   ├── test_models.py
│   └── test_metrics.py
├── docs/
│   ├── PROJECT_SPECIFICATION.md
│   ├── PROJECT_CODING_STANDARDS.md
│   ├── methodology.md
│   └── adr/
│       ├── 0001-simulation-models-and-parameterization.md
│       └── 0002-educational-aids-and-visual-layer.md
├── AGENTS.md
├── SOFTWARE_DEVELOPMENT_GUIDELINES.md
├── README.md
├── LICENSE
├── .pre-commit-config.yaml
├── pyproject.toml
├── uv.lock
└── .gitignore
```

---

# 7. Verification & Validation

## 7.1. Verification Strategy

Deterministic `pytest` unit tests using synthetic price/return series and mocked `yfinance` calls (zero live network requests), static checks (`ruff`, `pyright`) via mandatory `pre-commit`, and manual end-to-end inspection of the deployed Streamlit dashboard across light and dark modes.

## 7.2. Test Plan

| Test ID | Requirement ID          | Test Description                                                                                                  | Expected Result                                                                                                | Status  |
| ------- | ----------------------- | ----------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ------- |
| TST-001 | FR-001, FR-012          | Mock `yfinance` for valid, `MultiIndex`, invalid, empty, and non-positive price series                            | Normalized `(Date, ticker)` frame + currency code returned; invalid inputs raise clear `ValueError`            | Pending |
| TST-002 | FR-002                  | Test D/W/M resampling, `Adj Close`/`Close`, `252`/`52`/`12` vs `365` toggle, and log-return calculation           | Exact match to reference log returns within `1e-9`                                                             | Pending |
| TST-003 | FR-003, FR-004          | Test auto-estimated $\mu$, $\sigma$, MLE $\nu$ (clamped $\ge 3.0$), and manual override precedence                | Estimates match reference; manual override supersedes auto for GBM/Student-t                                   | Pending |
| TST-004 | FR-005, FR-006, NFR-002 | Fixed-seed reproducibility across GBM, Bootstrap, and Student-t                                                   | Bit-for-bit identical path arrays for identical seeds                                                          | Pending |
| TST-005 | FR-005, NFR-002         | Large-$N$ Monte Carlo moment convergence test (GBM & variance-scaled Student-t)                                   | Empirical mean and std of terminal log returns match theoretical drift/volatility within statistical tolerance | Pending |
| TST-006 | FR-005, FR-012          | Zero-volatility and low-$\nu$ Student-t edge cases                                                                | Zero vol yields deterministic drift path; fitted $\nu < 3$ clamps safely to `3.0`                              | Pending |
| TST-007 | FR-007, FR-008          | Scale to initial investment; compute P5/P25/P50/P75/P95, mean/median, prob. of profit & target, path max drawdown | Exact match against independent NumPy reference calculations within `1e-9`                                     | Pending |
| TST-008 | FR-009                  | Compute horizon-end VaR and CVaR at `90%`, `95%`, `99%` on synthetic terminal distributions                       | Exact loss values and percentages (`CVaR >= VaR`) within `1e-9`                                                | Pending |
| TST-009 | NFR-003                 | Run `uv run pytest --cov=monte_carlo_simulator`                                                                   | Line coverage `>85%` on calculation modules                                                                    | Pending |
| TST-010 | NFR-001                 | Inspect imports in `data.py`, `models.py`, `metrics.py`, `explanations.py`                                        | Zero `streamlit` or `plotly` imports                                                                           | Pending |

## 7.3. Validation Criteria

All three simulation models behave faithfully against analytical/empirical references, `https://mcsim.yudaworks.com` loads cleanly on default `^JKSE` settings, and both hiring managers and beginners can interpret every visual and metric accurately.

## 7.4. Performance Evaluation

- Unit tests run in seconds locally with zero network calls.
- Default run (`1,000` paths × `252` steps) completes interactively under 1 second on cached data; max cap (`10,000` paths) remains comfortably within free-tier Streamlit Cloud memory.

## 7.5. Requirements Traceability

| Requirement ID         | Design / Component        | Implementation Reference                                | Test ID                   |
| ---------------------- | ------------------------- | ------------------------------------------------------- | ------------------------- |
| FR-001, FR-002, FR-012 | Data Loader               | `data.py`                                               | TST-001, TST-002          |
| FR-003, FR-004         | Parameter Estimation      | `models.py`                                             | TST-003                   |
| FR-005, FR-006         | Simulation Engine         | `models.py`                                             | TST-004, TST-005, TST-006 |
| FR-007, FR-008         | Scaling & Summary Metrics | `metrics.py`                                            | TST-007                   |
| FR-009                 | VaR / CVaR Snapshot       | `metrics.py`                                            | TST-008                   |
| FR-010, FR-011         | Charts, Education & UI    | `charts.py`, `explanations.py`, `app.py`                | Inspection                |
| NFR-001                | Layer Isolation           | `data.py`, `models.py`, `metrics.py`, `explanations.py` | TST-010                   |
| NFR-003                | Test Coverage             | `tests/`                                                | TST-009                   |

---

# 8. Risks, Assumptions & Constraints

## 8.1. Assumptions

- `yfinance` remains publicly accessible without API keys and provides price history for `^JKSE`, `^GSPC`, and standard tickers.
- Currency metadata returned by `yfinance` (`ticker.info` / `fast_info`) may be missing for some tickers; the app falls back cleanly to a currency-neutral label.
- Streamlit Community Cloud installs `pyproject.toml` dependencies (or exported `requirements.txt`) cleanly on Python `>=3.12`.

## 8.2. Constraints

- Strictly $0 budget (free and open-source stack only).
- 1–2 day target turnaround.
- Individual developer (Agra Yuda).

## 8.3. Dependencies

- Python packages listed in Section 5.1.
- Yahoo Finance availability via `yfinance`.
- GitHub, Streamlit Community Cloud, and Cloudflare accounts.

## 8.4. Risk Assessment

| ID      | Risk                                                                         | Probability | Impact | Mitigation Strategy                                                                                        |
| ------- | ---------------------------------------------------------------------------- | ----------- | ------ | ---------------------------------------------------------------------------------------------------------- |
| RSK-001 | `yfinance` rate limits or `MultiIndex` schema shifts                         | Medium      | Medium | Cache with `ttl=3600`, normalize columns in `data.py`, mock in tests.                                      |
| RSK-002 | Extreme Student-t draws / `np.exp` overflow on long horizons                 | Medium      | Medium | Clamp $\nu \ge 3.0$, validate horizon/volatility inputs, guard log-cumulative sums against overflow.       |
| RSK-003 | Beginners misinterpreting `mean` vs. `median` on skewed log-normal paths     | Medium      | Medium | Highlight **median** as typical outcome and include a plain-English skew explanation in `explanations.py`. |
| RSK-004 | High path counts exhausting free-tier Streamlit Cloud RAM or lagging browser | Low–Medium  | Medium | Cap simulations at `10,000` paths and fan-chart overlays at `100` sample trajectories.                     |
| RSK-005 | Scope creep beyond 1–2 day timeline                                          | Medium      | Medium | Keep multi-asset portfolios, DCA, block bootstrap, full VaR suite, and CSV exports out of v1.              |

---

# 9. Results & Evaluation

_To be completed after implementation, testing, and deployment._

---

# 10. Limitations & Future Improvements

## 10.1. Current Limitations

- Single-asset mode only; does not model multi-asset diversification or cross-asset correlation.
- Assumes constant volatility across the forecast horizon (no volatility clustering / regime switching).
- Historical Bootstrapping (i.i.d.) breaks serial dependence in volatility clusters.
- Depends on Yahoo Finance data availability via `yfinance`.
- Not investment advice; strictly educational and analytical.

## 10.2. Future Improvements (v2 Backlog)

- Weighted multi-asset correlated portfolio simulation (Cholesky decomposition).
- Recurring contributions / dollar-cost averaging (DCA) schedule.
- Jump-diffusion (Merton) model or block bootstrapping.
- Integration into an aggregate quant/portfolio dashboard alongside _Returns Volatility Dashboard_, _Correlation Heatmap_, _Beta & CAPM Regression_, and the planned standalone _VaR_ project.

## 10.3. Potential Extensions

- Regime-switching or GARCH-driven dynamic volatility inputs.

---

# 11. References & Supporting Materials

## 11.1. References

1. ISO/IEC/IEEE 29148:2018 — Systems and software engineering — Life cycle processes — Requirements engineering.
2. Hull, J. C. — _Options, Futures, and Other Derivatives_ (GBM and Itô's lemma).
3. Glasserman, P. — _Monte Carlo Methods in Financial Engineering_ (simulation design and caveats).
4. NumPy `np.random.Generator` documentation — https://numpy.org/doc/stable/reference/random/generator.html
5. `scipy.stats.t` documentation — https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.t.html
6. `yfinance` documentation — https://ranaroussi.github.io/yfinance/

## 11.2. Supporting Documents

- `docs/PROJECT_CODING_STANDARDS.md`
- `docs/methodology.md`
- `docs/adr/0001-simulation-models-and-parameterization.md`
- `docs/adr/0002-educational-aids-and-visual-layer.md`
- `SOFTWARE_DEVELOPMENT_GUIDELINES.md`
- `AGENTS.md`
- `README.md`

## 11.3. Glossary & Abbreviations

| Term                     | Definition                                                                                      |
| ------------------------ | ----------------------------------------------------------------------------------------------- |
| GBM                      | Geometric Brownian Motion: stochastic process modeling asset prices with log-normal returns.    |
| Itô Correction           | Adjustment ($-\frac{1}{2}\sigma^2$) converting arithmetic drift to median log-return drift.     |
| Historical Bootstrapping | Non-parametric resampling of past empirical log returns with replacement.                       |
| Student-t ($\nu$)        | Heavy-tailed symmetric distribution controlled by degrees of freedom $\nu$.                     |
| VaR / CVaR               | Value at Risk (loss threshold at confidence $c$) and Conditional VaR (average loss beyond VaR). |
| Max Drawdown             | Largest peak-to-trough percentage drop along a simulated price path.                            |

---

# 12. Document Revision History

| Version | Date       | Author    | Description of Changes                                                    |
| ------- | ---------- | --------- | ------------------------------------------------------------------------- |
| 1.0.0   | 2026-12-29 | Agra Yuda | Initial draft generated from approved Phase 3 Project Definition Summary. |

---

**END OF DOCUMENT**
