"""Streamlit web dashboard for the Monte Carlo Simulator."""

from __future__ import annotations

from datetime import date, timedelta
from typing import cast

import streamlit as st

from monte_carlo_simulator.charts import (
    MAX_SAMPLE_PATHS,
    build_fan_chart,
    build_terminal_histogram,
)
from monte_carlo_simulator.data import (
    DEFAULT_TICKER,
    AssetData,
    Frequency,
    PriceBasis,
    get_periods_per_year,
    load_asset_data,
)
from monte_carlo_simulator.explanations import (
    CHART_GUIDES,
    GLOSSARY_ITEMS,
    KPI_TOOLTIPS,
    LIMITATION_BULLETS,
    MODEL_DESCRIPTIONS,
    MODEL_LABELS,
    SIDEBAR_TOOLTIPS,
    describe_parameter_mode_note,
    format_value,
    summarize_outcome_caption,
    summarize_skew_caption,
)
from monte_carlo_simulator.metrics import (
    DEFAULT_INITIAL_INVESTMENT,
    SUPPORTED_CONFIDENCE_LEVELS,
    summarize_simulation,
)
from monte_carlo_simulator.models import (
    MAX_PATHS,
    MIN_STUDENT_T_DF,
    ParameterMode,
    SimulationModel,
    estimate_parameters,
    simulate_paths,
)

_FREQUENCY_OPTIONS: dict[str, Frequency] = {
    "Daily": "D",
    "Weekly": "W",
    "Monthly": "M",
}
_STEP_LABELS: dict[Frequency, str] = {"D": "Day", "W": "Week", "M": "Month"}


@st.cache_data(ttl=3600, show_spinner="Fetching historical market data...")
def _cached_load_asset_data(
    ticker: str,
    start_date: date,
    end_date: date,
    frequency: Frequency,
    price_basis: PriceBasis,
    use_365_days: bool,
) -> AssetData:
    """Cache yfinance price fetches for 1 hour across parameter tweaks."""
    return load_asset_data(
        ticker=ticker,
        start_date=start_date,
        end_date=end_date,
        frequency=frequency,
        price_basis=price_basis,
        use_365_days=use_365_days,
    )


def main() -> None:
    """Render the interactive Monte Carlo Simulator Streamlit application."""
    st.set_page_config(
        page_title="Monte Carlo Simulator",
        page_icon="📈",
        layout="wide",
    )

    st.title("Monte Carlo Simulator")
    st.caption(
        "Single-asset stochastic path simulation (GBM, Historical Bootstrapping, "
        "and Student-t shocks) — educational and analytical tool only, not "
        "investment advice."
    )

    today = date.today()
    default_start = today - timedelta(days=3 * 365)

    with st.sidebar:
        st.header("Data Settings")
        ticker_input = st.text_input(
            "Ticker Symbol",
            value=DEFAULT_TICKER,
            help=SIDEBAR_TOOLTIPS["ticker"],
        )
        start_date = st.date_input(
            "Start Date",
            value=default_start,
            max_value=today - timedelta(days=7),
            help=SIDEBAR_TOOLTIPS["start_date"],
        )
        end_date = st.date_input(
            "End Date",
            value=today,
            max_value=today,
            help=SIDEBAR_TOOLTIPS["end_date"],
        )
        freq_label = st.selectbox(
            "Return Frequency",
            options=list(_FREQUENCY_OPTIONS.keys()),
            index=0,
            help=SIDEBAR_TOOLTIPS["frequency"],
        )
        frequency = _FREQUENCY_OPTIONS[freq_label]
        use_365_days = False
        if frequency == "D":
            use_365_days = st.checkbox(
                "Use 365 days/year (crypto / 24-7)",
                value=False,
                help=SIDEBAR_TOOLTIPS["use_365_days"],
            )
        price_basis = cast(
            PriceBasis,
            st.radio(
                "Price Basis",
                options=["Adj Close", "Close"],
                horizontal=True,
                help=SIDEBAR_TOOLTIPS["price_basis"],
            ),
        )

        st.divider()
        st.header("Simulation Model")
        model = cast(
            SimulationModel,
            st.selectbox(
                "Model",
                options=list(MODEL_LABELS.keys()),
                format_func=lambda m: MODEL_LABELS[cast(SimulationModel, m)],
                index=0,
                help=SIDEBAR_TOOLTIPS["model"],
            ),
        )
        st.caption(MODEL_DESCRIPTIONS[model])

        if model == "bootstrap":
            parameter_mode: ParameterMode = "auto"
            st.info(describe_parameter_mode_note(model, parameter_mode))
        else:
            mode_label = st.radio(
                "Parameter Estimation",
                options=["Auto-Estimate", "Manual Override"],
                horizontal=True,
                help=SIDEBAR_TOOLTIPS["parameter_mode"],
            )
            parameter_mode = "auto" if mode_label == "Auto-Estimate" else "manual"
            st.caption(describe_parameter_mode_note(model, parameter_mode))

    if start_date >= end_date:
        st.error("Start Date must be strictly earlier than End Date.")
        st.stop()

    try:
        asset = _cached_load_asset_data(
            ticker=ticker_input,
            start_date=start_date,
            end_date=end_date,
            frequency=frequency,
            price_basis=price_basis,
            use_365_days=use_365_days,
        )
    except Exception as exc:
        st.error(f"Could not load market data: {exc}")
        st.stop()

    periods_per_year = get_periods_per_year(frequency, use_365_days=use_365_days)
    estimated = estimate_parameters(asset.log_returns, periods_per_year)

    manual_mu: float | None = None
    manual_sigma: float | None = None
    manual_df_t: float | None = None

    with st.sidebar:
        if parameter_mode == "manual" and model != "bootstrap":
            manual_mu_pct = st.number_input(
                "Annualized Drift μ (%)",
                value=round(estimated.mu * 100.0, 2),
                step=0.5,
                help=SIDEBAR_TOOLTIPS["manual_mu"],
            )
            manual_sigma_pct = st.number_input(
                "Annualized Volatility σ (%)",
                min_value=0.0,
                value=round(estimated.sigma * 100.0, 2),
                step=0.5,
                help=SIDEBAR_TOOLTIPS["manual_sigma"],
            )
            manual_mu = manual_mu_pct / 100.0
            manual_sigma = manual_sigma_pct / 100.0
            if model == "student_t":
                manual_df_t = st.number_input(
                    "Degrees of Freedom (ν)",
                    min_value=MIN_STUDENT_T_DF,
                    value=round(estimated.df_t, 2),
                    step=0.5,
                    help=SIDEBAR_TOOLTIPS["manual_df_t"],
                )

        st.divider()
        st.header("Horizon & Portfolio")
        step_label = _STEP_LABELS[frequency]
        horizon_steps = int(
            st.number_input(
                f"Forecast Horizon ({step_label}s)",
                min_value=1,
                max_value=periods_per_year * 10,
                value=periods_per_year,
                step=1,
                help=SIDEBAR_TOOLTIPS["horizon_steps"],
            )
        )
        n_paths = int(
            st.number_input(
                "Simulated Paths",
                min_value=100,
                max_value=MAX_PATHS,
                value=1_000,
                step=100,
                help=SIDEBAR_TOOLTIPS["n_paths"],
            )
        )
        n_sample_paths = int(
            st.slider(
                "Sample Paths Overlaid",
                min_value=0,
                max_value=MAX_SAMPLE_PATHS,
                value=25,
                step=5,
                help=SIDEBAR_TOOLTIPS["n_sample_paths"],
            )
        )
        initial_investment = float(
            st.number_input(
                "Initial Investment",
                min_value=1.0,
                value=DEFAULT_INITIAL_INVESTMENT,
                step=1_000.0,
                help=SIDEBAR_TOOLTIPS["initial_investment"],
            )
        )
        use_target = st.checkbox("Set Target Value", value=False)
        target_value: float | None = None
        if use_target:
            target_value = float(
                st.number_input(
                    "Target Value",
                    min_value=1.0,
                    value=round(initial_investment * 1.15, 0),
                    step=500.0,
                    help=SIDEBAR_TOOLTIPS["target_value"],
                )
            )
        confidence_pct = st.selectbox(
            "VaR / CVaR Confidence",
            options=[int(round(c * 100)) for c in SUPPORTED_CONFIDENCE_LEVELS],
            index=1,
            format_func=lambda pct: f"{pct}%",
            help=SIDEBAR_TOOLTIPS["confidence_level"],
        )
        confidence_level = confidence_pct / 100.0

        use_seed = st.checkbox("Fix Random Seed", value=False)
        seed: int | None = None
        if use_seed:
            seed = int(
                st.number_input(
                    "RNG Seed",
                    min_value=0,
                    value=42,
                    step=1,
                    help=SIDEBAR_TOOLTIPS["seed"],
                )
            )

    try:
        sim = simulate_paths(
            spot_price=asset.spot_price,
            log_returns=asset.log_returns,
            horizon_steps=horizon_steps,
            n_paths=n_paths,
            periods_per_year=periods_per_year,
            model=model,
            parameter_mode=parameter_mode,
            manual_mu=manual_mu,
            manual_sigma=manual_sigma,
            manual_df_t=manual_df_t,
            seed=seed,
        )
        summary = summarize_simulation(
            sim.paths,
            spot_price=asset.spot_price,
            initial_investment=initial_investment,
            target_value=target_value,
            confidence_level=confidence_level,
        )
    except Exception as exc:
        st.error(f"Simulation failed: {exc}")
        st.stop()

    currency = asset.currency
    st.markdown(
        summarize_outcome_caption(asset.ticker, model, summary, currency=currency)
    )
    st.caption(
        f"Spot price ($S_0$): **{format_value(asset.spot_price, currency)}** · "
        f"Historical sample: **{len(asset.log_returns)}** "
        f"{step_label.lower()} returns · "
        f"Annualized drift (μ): **{sim.params.mu * 100:.2f}%** · "
        f"Volatility (σ): **{sim.params.sigma * 100:.2f}%**"
        + (f" · Student-t ν: **{sim.params.df_t:.2f}**" if model == "student_t" else "")
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "Median Terminal Value (P50)",
        format_value(summary.median_terminal, currency),
        help=KPI_TOOLTIPS["median_terminal"],
    )
    k2.metric(
        "Mean Terminal Value",
        format_value(summary.mean_terminal, currency),
        help=KPI_TOOLTIPS["mean_terminal"],
    )
    k3.metric(
        "Probability of Profit",
        f"{summary.prob_profit * 100:.1f}%",
        help=KPI_TOOLTIPS["prob_profit"],
    )
    if summary.prob_target is not None:
        k4.metric(
            "Probability of Target",
            f"{summary.prob_target * 100:.1f}%",
            help=KPI_TOOLTIPS["prob_target"],
        )
    else:
        k4.metric(
            "90% Range (P5–P95)",
            f"{format_value(summary.p5_terminal)} – "
            f"{format_value(summary.p95_terminal)}",
            help=KPI_TOOLTIPS["p5_p95"],
        )

    r1, r2, r3, r4 = st.columns(4)
    r1.metric(
        f"{confidence_pct}% VaR (Horizon-End)",
        f"{format_value(summary.var_amount, currency)}",
        delta=f"{summary.var_pct * 100:.1f}% of start",
        delta_color="inverse",
        help=KPI_TOOLTIPS["var"],
    )
    r2.metric(
        f"{confidence_pct}% CVaR (Expected Shortfall)",
        f"{format_value(summary.cvar_amount, currency)}",
        delta=f"{summary.cvar_pct * 100:.1f}% of start",
        delta_color="inverse",
        help=KPI_TOOLTIPS["cvar"],
    )
    r3.metric(
        "Median Max Drawdown",
        f"{summary.median_max_drawdown * 100:.1f}%",
        help=KPI_TOOLTIPS["max_drawdown"],
    )
    r4.metric(
        "95th-Pct Max Drawdown",
        f"{summary.p95_max_drawdown * 100:.1f}%",
        help=KPI_TOOLTIPS["max_drawdown"],
    )
    st.caption(
        summarize_skew_caption(
            summary.mean_terminal,
            summary.median_terminal,
            summary.initial_investment,
            currency=currency,
        )
    )

    tab_fan, tab_hist, tab_docs = st.tabs(
        ["Simulation Fan Chart", "Terminal Distribution", "Glossary & Methodology"]
    )
    with tab_fan:
        fan_fig = build_fan_chart(
            summary,
            ticker=asset.ticker,
            model_label=MODEL_LABELS[model],
            step_label=step_label,
            currency=currency,
            n_sample_paths=n_sample_paths,
        )
        st.plotly_chart(fan_fig, width="stretch")
        with st.expander("How to read this chart"):
            st.markdown(CHART_GUIDES["fan_chart"])

    with tab_hist:
        hist_fig = build_terminal_histogram(
            summary,
            ticker=asset.ticker,
            model_label=MODEL_LABELS[model],
            currency=currency,
        )
        st.plotly_chart(hist_fig, width="stretch")
        with st.expander("How to read this chart"):
            st.markdown(CHART_GUIDES["histogram"])

    with tab_docs:
        st.subheader("Core Formulas")
        st.latex(r"r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)")
        st.latex(
            r"S_{t+\Delta t} = S_t \exp\left[\left(\mu - \frac{1}{2}\sigma^2\right)"
            r"\Delta t + \sigma\sqrt{\Delta t}\,Z\right]"
        )
        st.latex(r"Z_t = T_\nu \sqrt{\frac{\nu - 2}{\nu}} \quad (\nu \ge 3.0)")
        st.latex(
            r"\text{VaR}_c = \text{Quantile}_c(V_0 - V_T), \qquad "
            r"\text{CVaR}_c = \mathbb{E}[V_0 - V_T \mid V_0 - V_T \ge \text{VaR}_c]"
        )

        st.subheader("Glossary")
        for term, definition in GLOSSARY_ITEMS:
            st.markdown(f"**{term}:** {definition}")

        st.subheader("Known Limitations")
        for bullet in LIMITATION_BULLETS:
            st.markdown(f"- {bullet}")


if __name__ == "__main__":
    main()
