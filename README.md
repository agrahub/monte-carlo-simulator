# Monte Carlo Simulator

> A modular, tested Python library and interactive Streamlit + Plotly web dashboard for running vectorized Monte Carlo price-path simulations—combining stochastic rigor for hiring managers with plain-English explanations for beginners.

---

## Table of Contents

- [Overview](#1-overview)
- [Features](#2-features)
- [Demo / Screenshots](#3-demo--screenshots)
- [Architecture & Methodology](#4-architecture--methodology)
- [Technology Stack](#5-technology-stack)
- [Prerequisites](#6-prerequisites)
- [Installation](#7-installation)
- [Usage](#8-usage)
- [Configuration](#9-configuration)
- [Project Structure](#10-project-structure)
- [Documentation](#11-documentation)
- [Testing & Validation](#12-testing--validation)
- [Deployment](#13-deployment)
- [Limitations](#14-limitations)
- [Roadmap](#15-roadmap)
- [Contributing](#16-contributing)
- [License](#17-license)
- [Contact](#18-contact)

---

# 1. Overview

## 1.1. Introduction

Monte Carlo Simulator retrieves historical price series for a single asset via `yfinance` (stocks, equity indices like `^JKSE` and `^GSPC`, ETFs, FX pairs, or crypto) and simulates thousands of plausible future value paths using vectorized NumPy computation. Users can compare **Geometric Brownian Motion (GBM)**, **Historical Bootstrapping**, and **variance-scaled Student-t shocks**, with auto-estimated or manual drift/volatility inputs—strictly decoupled from the Streamlit UI.

## 1.2. Motivation

Built as the fourth standalone quantitative finance portfolio project (following _Returns Volatility Dashboard_ at `volda.yudaworks.com`, _Correlation Heatmap_ at `corrheat.yudaworks.com`, and _Beta & CAPM Regression_ at `betacap.yudaworks.com`) to explore stochastic modeling and path-dependent risk before potentially combining components into an aggregate portfolio/risk dashboard.

## 1.3. Objectives

- Expose every simulation assumption transparently (model, lookback window, annualization factor, drift/volatility source, RNG seed).
- Pair rigorous vectorized simulation outputs (percentiles, goal probabilities, path max drawdown, horizon-end VaR/CVaR snapshot) with progressive-disclosure educational aids in `explanations.py`.
- Maintain `>85%` `pytest` coverage on calculation modules with zero live network calls in unit tests.

## 1.4. Intended Audience

Technical recruiters, hiring managers, quantitative finance beginners, finance students, and retail investors exploring probabilistic price forecasting and risk uncertainty.

---

# 2. Features

- **Single-Asset Flexibility:** Supports any valid `yfinance` ticker (default: `^JKSE`), including stocks, indices, ETFs, FX, and crypto.
- **Selectable Simulation Models:** **GBM** (default, Itô-adjusted), **i.i.d. Historical Bootstrapping**, and **variance-scaled Student-t shocks** ($\nu \ge 3.0$).
- **Auto-Estimate & Manual Override:** Estimate annualized $\mu$, $\sigma$, and $\nu$ from historical log returns, or override them to stress-test hypothetical scenarios (parametric models).
- **Interactive Fan Chart & Sample Paths:** Percentile bands (P5, P25, P50/median, P75, P95) overlaid with up to 100 sample trajectories.
- **Terminal Distribution Histogram:** Final simulated value distribution with initial investment, mean, median, VaR threshold, and optional target markers.
- **KPI Summary & Risk Snapshot:** Mean/median terminal value, P5–P95 range, probability of profit & target, median/P95 path max drawdown, and lightweight horizon-end VaR/CVaR (`90%`/`95%`/`99%`).
- **Progressive-Disclosure Education:** Tooltips, collapsible chart guides, plain-English skew explanations, and a Glossary & Methodology tab.

---

# 3. Demo / Screenshots

- **Live Demo:** [https://mcsim.yudaworks.com](https://mcsim.yudaworks.com)
- **Screenshots:** ![Dashboard Overview](docs/assets/overview.png)

---

# 4. Architecture & Methodology

The repository separates data loading (`data.py`), stochastic simulation (`models.py`), risk metrics (`metrics.py`), and educational copy (`explanations.py`) from Plotly chart builders (`charts.py`) and the Streamlit UI (`app.py`).

```mermaid
flowchart LR
    U["User / Browser"] --> UI["app.py (Streamlit UI)"]
    UI --> DATA["data.py (yfinance & Log Returns)"]
    DATA --> MOD["models.py (GBM, Bootstrap, Student-t)"]
    MOD --> MET["metrics.py (Percentiles, Drawdown, VaR/CVaR)"]
    MOD --> CHARTS["charts.py (Plotly Figures)"]
    MET --> CHARTS
    EXP["explanations.py (In-App Education)"] --> UI
    CHARTS --> UI
    MET --> UI
```

Detailed mathematical formulas, variance scaling, and limitations are documented in [docs/methodology.md](https://www.google.com/search?q=docs%2Fmethodology.md).

---

# 5. Technology Stack

| Technology / Tool                 | Version                | Purpose                                                          |
| --------------------------------- | ---------------------- | ---------------------------------------------------------------- |
| Python                            | `>=3.12` (local: 3.14) | Core language                                                    |
| `uv` / `hatchling`                | Latest compatible      | Environment, build backend, and lockfile management              |
| `numpy`                           | Latest compatible      | Vectorized simulation via `np.random.Generator`                  |
| `pandas`                          | Latest compatible      | Time-series alignment, resampling, standardized returns contract |
| `scipy`                           | Latest compatible      | Student-t MLE fitting and distribution sampling                  |
| `yfinance`                        | Latest compatible      | Historical asset price & currency metadata retrieval             |
| `plotly`                          | Latest compatible      | Interactive fan chart and histogram visualizations               |
| `streamlit`                       | Latest compatible      | Web dashboard UI                                                 |
| `pytest` / `pytest-cov`           | Latest compatible      | Automated testing and coverage                                   |
| `ruff` / `pyright` / `pre-commit` | Latest compatible      | Linting, formatting, type checking, commit hooks                 |

---

# 6. Prerequisites

- `uv`
- Python `>=3.12`
- Git
- Internet access (for live `yfinance` market data fetching)

---

# 7. Installation

```bash
git clone https://github.com/agrahub/monte-carlo-simulator.git
cd monte-carlo-simulator
uv sync
uv run pre-commit install  # mandatory: runs ruff + pyright checks on git commit
```

_(Note: `pyproject.toml`, `uv.lock`, and package files will be created during repository initialization.)_

---

# 8. Usage

```bash
# [Placeholder — confirm exact entry command after repository initialization]
uv run streamlit run src/monte_carlo_simulator/app.py
```

---

# 9. Configuration

| Parameter             | Description                                             | Default Value           |
| --------------------- | ------------------------------------------------------- | ----------------------- |
| Ticker                | Single `yfinance` asset symbol                          | `^JKSE` (IHSG)          |
| Start / End Date      | Separate historical lookback date selectors             | 3 years ending today    |
| Frequency             | Resampling frequency (`Daily` / `Weekly` / `Monthly`)   | `Daily`                 |
| Annualization Factor  | Trading periods/year (`252`/`52`/`12`, or `365` toggle) | `252` (Daily)           |
| Price Basis           | `Adj Close` or raw `Close`                              | `Adj Close`             |
| Simulation Model      | `gbm`, `bootstrap`, or `student_t`                      | `gbm`                   |
| Parameter Mode        | `auto` (historical fit) or `manual` override            | `auto`                  |
| Forecast Horizon      | Future projection length                                | `1 year` (`252` steps)  |
| Simulated Paths       | Number of Monte Carlo trajectories (`max 10,000`)       | `1,000`                 |
| Sample Path Overlays  | Individual paths drawn on fan chart (`max 100`)         | `25`                    |
| Initial Investment    | Starting portfolio value                                | `10,000`                |
| VaR / CVaR Confidence | Tail confidence level (`90%` / `95%` / `99%`)           | `95%`                   |
| RNG Seed              | Optional integer for reproducible runs                  | `None` (random)         |
| Cache TTL             | Streamlit `yfinance` cache lifetime                     | `3600` seconds (1 hour) |

---

# 10. Project Structure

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
├── uv.lock
└── pyproject.toml
```

---

# 11. Documentation

| Document                                                                                              | Description                                                         |
| ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| [AI Agent Instructions](AGENTS.md)                                                                    | Instructions and workflows for AI coding agents.                    |
| [Software Development Guidelines](https://www.google.com/search?q=SOFTWARE_DEVELOPMENT_GUIDELINES.md) | General software engineering principles and practices.              |
| [Project Specification](https://www.google.com/search?q=docs%2FPROJECT_SPECIFICATION.md)              | Project requirements, scope, architecture, and implementation plan. |
| [Project Coding Standards](https://www.google.com/search?q=docs%2FPROJECT_CODING_STANDARDS.md)        | Project-specific coding conventions and implementation standards.   |
| [Methodology \& Math](https://www.google.com/search?q=docs%2Fmethodology.md)                          | Exact formulas, variance scaling, and model limitations.            |
| [Architecture Decision Records](https://www.google.com/search?q=docs%2Fadr%2F)                        | Records of significant architectural and technical decisions.       |

---

# 12. Testing & Validation

```bash
uv run pytest --cov=monte_carlo_simulator --cov-report=term-missing
uv run ruff check .
uv run pyright
```

Target: `>85%` coverage on `src/monte_carlo_simulator/` calculation modules with zero live network calls in unit tests.

---

# 13. Deployment

Target platform: **Streamlit Community Cloud** connected to this GitHub repository (with runtime dependencies exported via `uv export --no-dev --no-hashes -o requirements.txt`), routed through **Cloudflare** custom domain / single redirect at `https://mcsim.yudaworks.com`. Final deployment steps will be updated once live.

---

# 14. Limitations

- Not investment advice; strictly educational and analytical.
- Single-asset mode only (no cross-asset correlation or portfolio diversification in v1).
- Assumes constant volatility across the forecast horizon; i.i.d. bootstrapping breaks volatility clustering.
- Depends on Yahoo Finance data availability via `yfinance`.
- VaR/CVaR metrics are lightweight horizon-end snapshots (no rolling/backtested VaR suite).

---

# 15. Roadmap

- [ ] v1: Core simulation library, `explanations.py`, `pytest` suite (`>85%` coverage), Streamlit + Plotly dashboard, public deployment at `mcsim.yudaworks.com`.
- [ ] v2: Multi-asset correlated portfolios (Cholesky), recurring contributions (DCA), jump-diffusion (Merton) / block bootstrapping, integration into an aggregate quant dashboard alongside the planned standalone **VaR** project.

---

# 16. Contributing

1. Fork the repository.
2. Create a new branch for your changes.
3. Implement changes following `docs/PROJECT_CODING_STANDARDS.md`.
4. Ensure `uv run pre-commit run --all-files` and `uv run pytest` pass.
5. Submit a pull request.

---

# 17. License

This project is distributed under the [MIT](https://www.google.com/search?q=LICENSE) License.

---

# 18. Contact

**Author:** Agra Yuda

- GitHub: https://github.com/agrahub
- Email: hub.agrayuda@gmail.com
- Live App: `[Placeholder — https://mcsim.yudaworks.com]`
