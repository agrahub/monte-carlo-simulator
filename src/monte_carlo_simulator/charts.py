"""Plotly figure builders for Monte Carlo simulation outputs."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from monte_carlo_simulator.explanations import format_value
from monte_carlo_simulator.metrics import SimulationSummary

MAX_SAMPLE_PATHS = 100
_ANNOTATION_BG = "rgba(128, 128, 128, 0.12)"
_ANNOTATION_BORDER = "rgba(128, 128, 128, 0.30)"


def build_fan_chart(
    summary: SimulationSummary,
    *,
    ticker: str,
    model_label: str,
    step_label: str = "Period",
    currency: str | None = None,
    n_sample_paths: int = 25,
) -> go.Figure:
    """Build an interactive percentile fan chart with capped sample trajectories."""
    if not (0 <= n_sample_paths <= MAX_SAMPLE_PATHS):
        raise ValueError(
            f"n_sample_paths must be between 0 and {MAX_SAMPLE_PATHS} "
            f"(got {n_sample_paths})."
        )

    steps = np.arange(summary.value_paths.shape[0])
    bands = summary.percentiles
    fig = go.Figure()

    # Outer 90% band (P5-P95)
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=bands.p95,
            mode="lines",
            line={"width": 0},
            name="P95",
            hovertemplate=f"{step_label} %{{x}}<br>P95: %{{y:,.0f}}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=bands.p5,
            mode="lines",
            line={"width": 0},
            fill="tonexty",
            fillcolor="rgba(59, 130, 246, 0.14)",
            name="P5–P95 (90% range)",
            hovertemplate=f"{step_label} %{{x}}<br>P5: %{{y:,.0f}}<extra></extra>",
        )
    )

    # Inner 50% band (P25-P75)
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=bands.p75,
            mode="lines",
            line={"width": 0},
            name="P75",
            hovertemplate=f"{step_label} %{{x}}<br>P75: %{{y:,.0f}}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=bands.p25,
            mode="lines",
            line={"width": 0},
            fill="tonexty",
            fillcolor="rgba(59, 130, 246, 0.28)",
            name="P25–P75 (50% range)",
            hovertemplate=f"{step_label} %{{x}}<br>P25: %{{y:,.0f}}<extra></extra>",
        )
    )

    # Capped sample trajectory overlays
    n_plot = min(n_sample_paths, summary.value_paths.shape[1])
    for idx in range(n_plot):
        fig.add_trace(
            go.Scatter(
                x=steps,
                y=summary.value_paths[:, idx],
                mode="lines",
                line={"width": 1, "color": "rgba(148, 163, 184, 0.30)"},
                hoverinfo="skip",
                name="Sample paths" if idx == 0 else None,
                showlegend=(idx == 0),
            )
        )

    # Median (P50) line
    fig.add_trace(
        go.Scatter(
            x=steps,
            y=bands.p50,
            mode="lines",
            line={"width": 2.5, "color": "#2563EB"},
            name="Median (P50)",
            hovertemplate=f"{step_label} %{{x}}<br>Median: %{{y:,.0f}}<extra></extra>",
        )
    )

    # Starting value baseline
    fig.add_hline(
        y=summary.initial_investment,
        line_dash="dash",
        line_color="rgba(128, 128, 128, 0.85)",
        annotation_text=f"Start: {format_value(summary.initial_investment, currency)}",
        annotation_position="top left",
        annotation_bgcolor=_ANNOTATION_BG,
        annotation_bordercolor=_ANNOTATION_BORDER,
    )

    # Optional target line
    if summary.target_value is not None:
        fig.add_hline(
            y=summary.target_value,
            line_dash="dot",
            line_color="#16A34A",
            annotation_text=f"Target: {format_value(summary.target_value, currency)}",
            annotation_position="bottom right",
            annotation_bgcolor=_ANNOTATION_BG,
            annotation_bordercolor=_ANNOTATION_BORDER,
        )

    unit_suffix = f" ({currency.upper()})" if currency and currency.strip() else ""
    fig.update_layout(
        title=f"{ticker} Simulated Portfolio Value — {model_label}",
        xaxis_title=f"Forecast Horizon ({step_label}s)",
        yaxis_title=f"Simulated Value{unit_suffix}",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0.0},
        margin={"l": 40, "r": 20, "t": 70, "b": 45},
    )
    return fig


def build_terminal_histogram(
    summary: SimulationSummary,
    *,
    ticker: str,
    model_label: str,
    currency: str | None = None,
    nbins: int = 50,
) -> go.Figure:
    """Build a histogram of terminal simulated values with labeled markers."""
    if nbins < 5:
        raise ValueError("nbins must be at least 5.")

    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=summary.terminal_values,
            nbinsx=nbins,
            marker_color="rgba(59, 130, 246, 0.65)",
            name="Terminal Outcomes",
            hovertemplate="Value: %{x:,.0f}<br>Paths: %{y}<extra></extra>",
        )
    )

    var_threshold = summary.initial_investment - summary.var_amount
    conf_pct = int(round(summary.confidence_level * 100))

    markers: list[tuple[float, str, str, str]] = [
        (
            summary.initial_investment,
            f"Start ({format_value(summary.initial_investment, currency)})",
            "rgba(128, 128, 128, 0.90)",
            "dash",
        ),
        (
            summary.median_terminal,
            f"Median ({format_value(summary.median_terminal, currency)})",
            "#2563EB",
            "solid",
        ),
        (
            summary.mean_terminal,
            f"Mean ({format_value(summary.mean_terminal, currency)})",
            "#0EA5E9",
            "dot",
        ),
        (
            var_threshold,
            f"{conf_pct}% VaR ({format_value(var_threshold, currency)})",
            "#DC2626",
            "dashdot",
        ),
    ]
    if summary.target_value is not None:
        markers.append(
            (
                summary.target_value,
                f"Target ({format_value(summary.target_value, currency)})",
                "#16A34A",
                "dot",
            )
        )

    for idx, (x_val, label, color, dash) in enumerate(markers):
        fig.add_vline(
            x=x_val,
            line_color=color,
            line_dash=dash,
            line_width=2,
            annotation_text=label,
            annotation_position="top" if idx % 2 == 0 else "top right",
            annotation_bgcolor=_ANNOTATION_BG,
            annotation_bordercolor=_ANNOTATION_BORDER,
        )

    unit_suffix = f" ({currency.upper()})" if currency and currency.strip() else ""
    fig.update_layout(
        title=f"{ticker} Terminal Value Distribution — {model_label}",
        xaxis_title=f"Terminal Portfolio Value{unit_suffix}",
        yaxis_title="Number of Simulated Paths",
        bargap=0.04,
        showlegend=False,
        margin={"l": 40, "r": 20, "t": 70, "b": 45},
    )
    return fig
