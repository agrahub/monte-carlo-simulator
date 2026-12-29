# PROJECT CODING STANDARDS

## 1. Document Control

| Field            | Description              |
| ---------------- | ------------------------ |
| Document Name    | Project Coding Standards |
| Project Name     | Monte Carlo Simulator    |
| Document Version | 1.0.0                    |
| Status           | Approved                 |
| Last Updated     | 2026-12-29               |
| Maintained By    | Agra Yuda                |

## 2. Purpose and Scope

### 2.1 Purpose

This document defines Python, framework, formatting, dependency, and testing conventions specific to `monte-carlo-simulator` to maintain consistency, readability, and maintainability.

### 2.2 Applicability

Applies to all source code in `src/monte_carlo_simulator/`, automated tests in `tests/`, and project configuration files.

### 2.3 Relationship with Other Documents

| Document                             | Responsibility                                  |
| ------------------------------------ | ----------------------------------------------- |
| `AGENTS.md`                          | Instructions and workflow for AI coding agents. |
| `SOFTWARE_DEVELOPMENT_GUIDELINES.md` | General software engineering principles.        |
| `docs/PROJECT_SPECIFICATION.md`      | Project requirements and specifications.        |
| `README.md`                          | Project overview, setup, and usage.             |
| `docs/adr/`                          | Architectural and technical decision records.   |

## 3. General Coding Conventions

### 3.1 Naming Conventions

| Element         | Convention         | Example                 |
| --------------- | ------------------ | ----------------------- |
| Variables       | `snake_case`       | `n_paths`               |
| Constants       | `UPPER_SNAKE_CASE` | `DEFAULT_TICKER`        |
| Functions       | `snake_case`       | `simulate_gbm_paths`    |
| Classes         | `PascalCase`       | `SimulationParams`      |
| Modules / Files | `snake_case.py`    | `models.py`             |
| Packages        | `snake_case`       | `monte_carlo_simulator` |

### 3.2 Formatting and Style

Formatting and import sorting are enforced by **`ruff`** configured in `pyproject.toml`:

- Indentation: 4 spaces (PEP 8).
- Maximum line length: 88 characters.
- Quote style: Double quotes (`"`).
- Import organization: Standard library, third-party, local package (`ruff` rule set `I`).

### 3.3 Comments and Documentation

- Document public functions in `data.py`, `models.py`, `metrics.py`, and `charts.py` using Google- or NumPy-style docstrings (parameters, return types, exceptions, and units).
- Explain non-obvious quantitative guards (e.g., Itô drift adjustment, Student-t variance scaling $\sqrt{(\nu - 2)/\nu}$, clamping $\nu \ge 3.0$, log-sum overflow protection).
- Keep user-facing educational copy inside `explanations.py` rather than embedding long prose strings in `app.py`.
- Avoid redundant comments that merely restate obvious code.

## 4. Language-Specific Standards

### 4.1 Python

**Version and Compatibility**

- Required language version: `>=3.12` (local dev: Python 3.14; no forced `.python-version` pin).

**Coding Conventions**

- Use explicit type annotations on all public function signatures (`from __future__ import annotations` where helpful).
- Use `dataclasses.dataclass(frozen=True)` for structured parameter and result containers (e.g., `SimulationParams`, `SimulationSummary`).
- Use `Literal` types for constrained options (`"gbm" | "bootstrap" | "student_t"`, `"auto" | "manual"`, `"D" | "W" | "M"`, `"Adj Close" | "Close"`).
- Vectorize simulation math in NumPy; avoid Python loops over simulated paths or time steps.
- Raise explicit exceptions (`ValueError`, `RuntimeError`) with actionable messages rather than returning silent `None` on invalid inputs.

**Code Quality Tools**

- Linter & Formatter: `ruff check` and `ruff format` (configured in `pyproject.toml`).
- Type Checker: `pyright` (`pythonVersion = "3.12"`, `typeCheckingMode = "standard"`).
- Pre-commit Hooks: **Mandatory** `pre-commit` configured in `.pre-commit-config.yaml` running `ruff-check`, `ruff-format`, and `pyright`.

## 5. Framework and Library Conventions

### 5.1 `numpy` & `scipy`

- Always create an explicit `rng = np.random.default_rng(seed)` (`np.random.Generator`); never mutate global legacy `np.random.seed(...)` state.
- Guard `np.exp(...)` against floating-point overflow on extreme draws and validate `sigma >= 0` and `nu >= 3.0` before sampling.
- Isolate `scipy.stats.t` fitting and sampling strictly inside `models.py`.

### 5.2 `pandas`

- Never mutate caller `DataFrame` / `Series` inputs in place; return new objects.
- Maintain the standardized returns-table shape: sorted, timezone-naive `DatetimeIndex` named `Date`, one numeric column named after the ticker.
- Explicitly document units (period decimal log return vs. annualized decimal $\mu$/$\sigma$ vs. monetary value) in names and docstrings.

### 5.3 `yfinance`

- Isolate all `yfinance` API calls strictly inside `data.py`; never import `yfinance` in `models.py`, `metrics.py`, `charts.py`, or `explanations.py`.
- Normalize both single-ticker and multi-ticker `MultiIndex` column layouts returned by `yfinance`.
- Treat currency metadata (`ticker.info` / `fast_info`) as optional and fall back cleanly when unavailable.

### 5.4 `streamlit` & `plotly`

- Keep `streamlit` code strictly inside `app.py`.
- Wrap `yfinance` fetches with `@st.cache_data(ttl=3600)`.
- Build Plotly `go.Figure` objects inside `charts.py` and render them with `st.plotly_chart(...)` in `app.py`.
- Use translucent neutral annotation fills (e.g., `rgba(128,128,128,0.12)`) rather than hardcoded white backgrounds so text stays legible in both light and dark modes.
- Never plot more than `100` individual sample trajectories on the fan chart.
- Pair colors with explicit labels, markers, or hover text so charts never rely on color alone.

## 6. Code Organization and Dependency Conventions

### 6.1 Module and Component Conventions

- `data.py`, `models.py`, `metrics.py`, and `explanations.py` MUST NOT import `streamlit` or `plotly`.
- Keep each module focused on one layer:
  - `data.py` — `yfinance` fetch, cleaning, resampling, log returns, currency metadata.
  - `models.py` — parameter estimation + vectorized GBM, i.i.d. Bootstrap, and variance-scaled Student-t path generators.
  - `metrics.py` — scaling, percentiles, probabilities, path max drawdown, horizon-end VaR/CVaR snapshot.
  - `charts.py` — Plotly fan chart and terminal histogram builders.
  - `explanations.py` — tooltips, collapsible chart guides, plain-English captions, skew notes, and Glossary & Methodology content.
  - `app.py` — Streamlit UI wiring and caching.

### 6.2 Dependency Conventions

- Manage dependencies exclusively with `uv` (`hatchling` build backend) and commit `uv.lock`.
- Follow the standardized `pyproject.toml` section order: `[build-system]` → `[tool.hatch.build.targets.wheel]` → `[project]` → `[dependency-groups]` → `[tool.ruff]` → `[tool.pyright]` → `[tool.pytest.ini_options]`.
- Export runtime dependencies for Streamlit Community Cloud via `uv export --no-dev --no-hashes -o requirements.txt`.

## 7. Error Handling and Logging Conventions

- Validate inputs at module boundaries: non-empty ticker, `start_date < end_date`, positive prices for log returns, `>= 2` return observations, `sigma >= 0`, `nu >= 3.0`, `1 <= n_paths <= 10_000`, `0 <= n_sample_paths <= 100`, `initial_investment > 0`.
- Surface user-facing errors and fallback warnings cleanly in Streamlit via `st.error()` / `st.warning()` / `st.info()` instead of raw tracebacks.
- Do not silently suppress exceptions.

## 8. Testing Code Conventions

### 8.1 Test Organization

- Test directory: `tests/` mirroring `src/monte_carlo_simulator/` (`test_data.py`, `test_models.py`, `test_metrics.py`).
- Test functions named `test_<unit>_<scenario>_<expected>()`.
- Shared synthetic DataFrames, path arrays, and mocked `yfinance` responses placed in `tests/conftest.py`.

### 8.2 Test Implementation

- Unit tests MUST be deterministic (fixed RNG seeds) and MUST NOT make live network calls to `yfinance`.
- Verify deterministic formulas with `pytest.approx` or `np.testing.assert_allclose` (tolerance `1e-9`), and statistical moment convergence with appropriate seeded tolerances.
- Run coverage via `uv run pytest --cov=monte_carlo_simulator --cov-report=term-missing`.

## 9. Project-Specific Implementation Restrictions

- Do not add CSV or raw simulated-path download features (explicitly out of scope).
- Do not use global `np.random.seed(...)`; pass explicit `Generator` instances or seeds.
- Do not mix UI widgets or Streamlit caching decorators into `data.py`, `models.py`, or `metrics.py`.
- Do not use raw `pip` or `venv` commands; use `uv` exclusively.
- Do not bypass `ruff`, `pyright`, or `pre-commit` checks without documented justification.

## 10. Exceptions and Deviations

Deviations require clear justification. Significant architectural or technical deviations should be recorded as an ADR in `docs/adr/`.

## 11. References and Supporting Materials

| Reference                   | Description                                                           |
| --------------------------- | --------------------------------------------------------------------- |
| PEP 8                       | Python style guide.                                                   |
| Ruff Documentation          | Linting and formatting reference.                                     |
| NumPy Random Generator Docs | Reproducible modern RNG API.                                          |
| `scipy.stats.t` Docs        | Student-t MLE fitting and sampling.                                   |
| `pyproject.toml`            | Authoritative dependency and tool configuration (created in Phase 7). |

## 12. Document Revision History

| Version | Date       | Changes       | Author    |
| ------- | ---------- | ------------- | --------- |
| 1.0.0   | 2026-12-29 | Initial draft | Agra Yuda |
