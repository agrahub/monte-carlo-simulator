# AGENTS.md

## 1. Project Context

- **Project Name:** Monte Carlo Simulator (`monte-carlo-simulator`)
- **Project Description:** Reusable, vectorized Python Monte Carlo simulation library (GBM, i.i.d. Historical Bootstrapping, variance-scaled Student-t) decoupled from an interactive Streamlit + Plotly web dashboard with built-in educational explanations, using `yfinance` single-asset price data.
- **Project Specification:** `docs/PROJECT_SPECIFICATION.md`

Before performing significant work, understand the relevant project context and existing implementation.

## 2. Documentation References

| Document                             | When to Consult                                                                                        |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| `README.md`                          | Understanding the project, installation, configuration, and usage.                                     |
| `docs/PROJECT_SPECIFICATION.md`      | Understanding requirements (`FR-*`, `NFR-*`), scope, constraints, and expected behavior.               |
| `docs/PROJECT_CODING_STANDARDS.md`   | Understanding project-specific Python, NumPy, SciPy, Ruff, Pyright, Streamlit, and pytest conventions. |
| `docs/methodology.md`                | Checking exact simulation equations, Itô correction, Student-t scaling, and VaR/CVaR definitions.      |
| `docs/adr/`                          | Understanding architectural decisions (model scope, parameterization, educational aids, visual layer). |
| `SOFTWARE_DEVELOPMENT_GUIDELINES.md` | Understanding general software engineering principles.                                                 |

Consult only the information necessary for the task.

## 3. Task Execution Workflow

1. **Understand:** Identify requested outcome, inspect relevant modules (`src/monte_carlo_simulator/`), and consult applicable docs.
2. **Plan:** Determine affected files and avoid changes outside the requested scope.
3. **Implement:** Follow `docs/PROJECT_CODING_STANDARDS.md`; keep `data.py`, `models.py`, `metrics.py`, and `explanations.py` free of `streamlit`/`plotly` imports. Install explicitly approved dependencies with `uv add <package>` (or `uv add --dev <package>`) so `pyproject.toml` and `uv.lock` stay synchronized.
4. **Verify:** Run `uv run pytest --cov=monte_carlo_simulator --cov-report=term-missing`, `uv run ruff check .`, and `uv run pyright` (and ensure mandatory `pre-commit` hooks pass).
5. **Report:** Summarize changes, files touched, test/verification results, and any remaining limitations.

## 4. Documentation and Decision Management

- Consult the PSD before changing requirements or scope (do not add CSV export, full VaR backtesting, or v2 backlog items into v1 unrequested).
- Keep in-app educational copy synchronized in `explanations.py` when adding or changing controls, metrics, or charts.
- Update `docs/adr/` for significant new architectural decisions.
- Update `docs/methodology.md` if simulation formulas or assumptions change.
- Update `README.md` if setup, entry commands, or deployment URLs change.

## 5. Change and Operation Boundaries

- Limit changes to the requested scope.
- Use `uv` for all environment, dependency, and execution commands (`uv run`, `uv add`, `uv sync`, `uv export`); do not use raw `pip`, `venv`, or unprefixed `pytest`/`ruff` commands.
- Do not introduce unnecessary dependencies beyond `pyproject.toml` and never edit `uv.lock` manually.
- Do not use global `np.random.seed(...)`; use `np.random.default_rng(seed)`.
- Do not make live `yfinance` calls in unit tests.
- Do not commit, push, publish, deploy, or perform destructive operations without explicit authorization.
- Never claim tests or checks passed unless they were actually executed.

## 6. Completion Criteria

A task is complete when the requested change is implemented, relevant `pytest`, `ruff`, `pyright`, and `pre-commit` checks have been run and reported, necessary doc updates are complete, and remaining limitations are noted.
