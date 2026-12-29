"""Progressive-disclosure educational copy and plain-English insight helpers."""

from __future__ import annotations

from monte_carlo_simulator.metrics import SimulationSummary
from monte_carlo_simulator.models import ParameterMode, SimulationModel

MODEL_LABELS: dict[SimulationModel, str] = {
    "gbm": "Geometric Brownian Motion (GBM)",
    "bootstrap": "Historical Bootstrapping (i.i.d.)",
    "student_t": "Student-t Shocks (Fat Tails)",
}

MODEL_DESCRIPTIONS: dict[SimulationModel, str] = {
    "gbm": (
        "Models future log returns as normally distributed with constant drift and "
        "volatility (Itô-adjusted). Standard baseline in quantitative finance."
    ),
    "bootstrap": (
        "Randomly resamples actual past period log returns with replacement. "
        "Preserves empirical skewness and fat tails from the selected lookback window."
    ),
    "student_t": (
        "Replaces normal shocks with variance-scaled Student-t draws (df >= 3.0) so "
        "volatility matches GBM while allowing heavier extreme tails."
    ),
}

SIDEBAR_TOOLTIPS: dict[str, str] = {
    "ticker": (
        "Any Yahoo Finance symbol: stocks (AAPL, BBCA.JK), indices (^JKSE, ^GSPC), "
        "ETFs, FX pairs, or crypto (BTC-USD)."
    ),
    "start_date": "Beginning of the historical window used to estimate returns.",
    "end_date": "End of the historical window. Latest price anchors S_0.",
    "frequency": "Observation spacing used for log returns and simulation steps.",
    "use_365_days": (
        "Use 365 daily periods/year instead of 252 (helpful for 24/7 crypto markets)."
    ),
    "price_basis": (
        "Adjusted Close accounts for dividends and splits; Close uses raw prices."
    ),
    "model": "Choose how random step returns are generated at each future period.",
    "parameter_mode": (
        "Auto-Estimate fits parameters from history; Manual Override lets you "
        "stress-test custom assumptions for parametric models."
    ),
    "manual_mu": "Annualized expected drift (decimal %). Used by GBM and Student-t.",
    "manual_sigma": "Annualized volatility (decimal %). Must be >= 0.",
    "manual_df_t": (
        "Student-t degrees of freedom (>= 3.0). Lower values produce fatter tails; "
        "high values approach normal GBM."
    ),
    "horizon_steps": "Number of future periods to project forward from S_0.",
    "n_paths": "Total Monte Carlo trajectories simulated (max 10,000).",
    "n_sample_paths": (
        "Number of individual paths overlaid on the fan chart (capped at 100 for "
        "smooth browser rendering; bands always use all simulated paths)."
    ),
    "initial_investment": "Starting portfolio value scaled from spot price S_0.",
    "target_value": "Optional goal value used to compute probability of reaching it.",
    "seed": (
        "Optional integer RNG seed. Using the same seed reproduces identical paths."
    ),
    "confidence_level": (
        "Confidence level for the lightweight end-of-horizon VaR/CVaR snapshot."
    ),
}

KPI_TOOLTIPS: dict[str, str] = {
    "median_terminal": (
        "Middle outcome (50th percentile). Preferred over mean as the 'typical' "
        "path because compounded returns are positively skewed."
    ),
    "mean_terminal": (
        "Simple average of all terminal outcomes. Often exceeds the median when "
        "a few very high upside paths pull the average up."
    ),
    "p5_p95": "90% central range: 5% of paths finish below P5 and 5% above P95.",
    "prob_profit": "Fraction of simulated paths ending above Initial Investment.",
    "prob_target": "Fraction of simulated paths ending at or above your target value.",
    "var": (
        "End-of-horizon Value at Risk: loss threshold exceeded only in the worst "
        "(1 - confidence)% of simulated outcomes."
    ),
    "cvar": (
        "End-of-horizon Conditional VaR (Expected Shortfall): average loss among "
        "outcomes at or beyond the VaR threshold."
    ),
    "max_drawdown": (
        "Largest peak-to-trough percentage drop experienced along each simulated path."
    ),
}

CHART_GUIDES: dict[str, str] = {
    "fan_chart": (
        "The **shaded bands** summarize 100% of simulated paths: the darker middle "
        "band spans P25–P75 (middle 50% of outcomes) and the lighter outer band spans "
        "P5–P95 (90% of outcomes). Faint lines show a sample of individual paths to "
        "illustrate volatility along the way."
    ),
    "histogram": (
        "Shows the distribution of **final portfolio values** at the end of the "
        "horizon. Vertical markers highlight your starting value, median outcome, "
        "mean outcome, VaR downside threshold, and optional target."
    ),
}

GLOSSARY_ITEMS: tuple[tuple[str, str], ...] = (
    (
        "Geometric Brownian Motion (GBM)",
        "A continuous-time stochastic model where log returns are normally "
        "distributed with constant drift and volatility.",
    ),
    (
        "Itô Correction (-0.5 * sigma^2)",
        "Adjusts arithmetic drift when stepping in log space so the expected "
        "compounded price matches exp(mu * t) rather than overstating growth.",
    ),
    (
        "Historical Bootstrapping",
        "Non-parametric resampling of past empirical log returns with replacement, "
        "preserving actual historical skewness and tail events.",
    ),
    (
        "Student-t Degrees of Freedom (nu)",
        "Controls tail thickness. Lower values (e.g., 4–6) create more extreme "
        "swings than a bell curve. Clamped >= 3.0 and variance-scaled to match sigma.",
    ),
    (
        "Value at Risk (VaR) & CVaR",
        "Horizon-end downside snapshot relative to initial investment. VaR marks "
        "the loss cutoff; CVaR averages the losses worse than that cutoff.",
    ),
    (
        "Path Maximum Drawdown",
        "Worst peak-to-trough percentage decline experienced at any point along "
        "a single simulated trajectory before recovering or finishing.",
    ),
)

LIMITATION_BULLETS: tuple[str, ...] = (
    "Single-asset scope only: cross-asset correlation and diversification are not "
    "modeled in v1.",
    "Constant volatility: parametric models do not simulate volatility clustering "
    "or structural regime shifts.",
    "i.i.d. independence: historical bootstrapping resamples single periods and "
    "breaks multi-day volatility streaks.",
    "No explicit jump shocks: sudden overnight gaps or macro crises are not "
    "modeled separately (jump-diffusion is v2 backlog).",
    "Lightweight risk snapshot: horizon-end VaR/CVaR is provided for quick context; "
    "multi-method VaR and backtesting are reserved for the planned standalone VaR "
    "project.",
    "Educational tool only: outputs depend on historical data or user assumptions "
    "and do not constitute investment advice.",
)


def format_value(amount: float, currency: str | None = None) -> str:
    """Format a monetary/value amount with optional ISO currency code."""
    prefix = f"{currency.strip().upper()} " if currency and currency.strip() else ""
    return f"{prefix}{amount:,.0f}"


def describe_parameter_mode_note(
    model: SimulationModel,
    parameter_mode: ParameterMode,
) -> str:
    """Return a short contextual note explaining active parameter handling."""
    if model == "bootstrap":
        return (
            "Manual drift/volatility overrides are disabled in Historical "
            "Bootstrapping mode because step returns are drawn directly from history."
        )
    if parameter_mode == "manual":
        return (
            "Manual Override is active: custom annualized parameters replace "
            "historical estimates (spot price S_0 still anchors to fetched data)."
        )
    return (
        "Auto-Estimate is active: parameters are derived from historical log returns "
        "over the selected lookback window."
    )


def summarize_skew_caption(
    mean_terminal: float,
    median_terminal: float,
    initial_investment: float,
    currency: str | None = None,
) -> str:
    """Explain the gap between mean and median terminal outcomes in plain English."""
    gap_pct = (
        abs(mean_terminal - median_terminal) / initial_investment * 100.0
        if initial_investment > 0.0
        else 0.0
    )
    if mean_terminal > median_terminal and gap_pct >= 2.0:
        return (
            f"The mean ({format_value(mean_terminal, currency)}) sits above the "
            f"median ({format_value(median_terminal, currency)}) because compounded "
            "returns are positively skewed—a smaller number of strong upside paths "
            "pull the average higher. Treat the **median** as the typical outcome."
        )
    return (
        f"Mean ({format_value(mean_terminal, currency)}) and median "
        f"({format_value(median_terminal, currency)}) outcomes are closely aligned "
        "for this horizon and volatility."
    )


def summarize_outcome_caption(
    ticker: str,
    model: SimulationModel,
    summary: SimulationSummary,
    *,
    currency: str | None = None,
) -> str:
    """Generate a concise plain-English summary of simulation results."""
    model_name = MODEL_LABELS[model]
    base = (
        f"Under **{model_name}** for **{ticker}**, the typical (median) ending value "
        f"is **{format_value(summary.median_terminal, currency)}** "
        f"(90% range: {format_value(summary.p5_terminal, currency)} to "
        f"{format_value(summary.p95_terminal, currency)}), with a "
        f"**{summary.prob_profit * 100:.1f}%** chance of finishing above the initial "
        f"{format_value(summary.initial_investment, currency)}."
    )
    if summary.prob_target is not None and summary.target_value is not None:
        base += (
            f" Probability of reaching your target "
            f"({format_value(summary.target_value, currency)}) is "
            f"**{summary.prob_target * 100:.1f}%**."
        )
    return base
