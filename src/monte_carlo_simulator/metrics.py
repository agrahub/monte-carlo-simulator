"""Portfolio value scaling, percentile bands, drawdown, and VaR/CVaR snapshot."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

DEFAULT_INITIAL_INVESTMENT = 10_000.0
SUPPORTED_CONFIDENCE_LEVELS: tuple[float, ...] = (0.90, 0.95, 0.99)
FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class PercentileBands:
    """Step-wise percentile trajectories across simulated portfolio value paths."""

    p5: FloatArray
    p25: FloatArray
    p50: FloatArray
    p75: FloatArray
    p95: FloatArray


@dataclass(frozen=True)
class SimulationSummary:
    """Aggregated summary statistics and lightweight risk snapshot for a run.

    Drawdowns are positive decimal fractions in [0, 1] (e.g., 0.15 = 15% drop).
    VaR and CVaR reflect end-of-horizon loss L = V_0 - V_T relative to
    initial_investment (positive amount = loss; negative = gain even in tail).
    """

    value_paths: FloatArray
    terminal_values: FloatArray
    initial_investment: float
    spot_price: float
    percentiles: PercentileBands
    mean_terminal: float
    median_terminal: float
    p5_terminal: float
    p95_terminal: float
    prob_profit: float
    prob_target: float | None
    target_value: float | None
    confidence_level: float
    var_amount: float
    var_pct: float
    cvar_amount: float
    cvar_pct: float
    median_max_drawdown: float
    p95_max_drawdown: float


def _validate_paths(paths: FloatArray) -> FloatArray:
    """Ensure paths is a finite 2D float64 array with shape (steps >= 2, paths >= 1)."""
    arr = np.asarray(paths, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 1:
        raise ValueError(
            "paths must be a 2D array with at least 2 rows and 1 column "
            f"(got shape {arr.shape})."
        )
    if not bool(np.all(np.isfinite(arr))):
        raise ValueError("paths must contain only finite values.")
    return arr


def scale_paths_to_value(
    price_paths: FloatArray,
    spot_price: float,
    initial_investment: float,
) -> FloatArray:
    """Scale simulated asset price paths to Simulated Portfolio Value."""
    if not math.isfinite(spot_price) or spot_price <= 0.0:
        raise ValueError("spot_price must be finite and strictly positive.")
    if not math.isfinite(initial_investment) or initial_investment <= 0.0:
        raise ValueError("initial_investment must be finite and strictly positive.")

    arr = _validate_paths(price_paths)
    return arr * (initial_investment / spot_price)


def compute_percentile_bands(value_paths: FloatArray) -> PercentileBands:
    """Compute step-wise P5, P25, P50, P75, and P95 trajectories across paths."""
    arr = _validate_paths(value_paths)
    qs = np.percentile(arr, [5.0, 25.0, 50.0, 75.0, 95.0], axis=1)
    return PercentileBands(
        p5=np.asarray(qs[0], dtype=np.float64),
        p25=np.asarray(qs[1], dtype=np.float64),
        p50=np.asarray(qs[2], dtype=np.float64),
        p75=np.asarray(qs[3], dtype=np.float64),
        p95=np.asarray(qs[4], dtype=np.float64),
    )


def compute_path_max_drawdowns(value_paths: FloatArray) -> FloatArray:
    """Compute maximum peak-to-trough drawdown fraction for each simulated path."""
    arr = _validate_paths(value_paths)
    if bool(np.any(arr <= 0.0)):
        raise ValueError("value_paths must be strictly positive for drawdown math.")

    running_peaks = np.maximum.accumulate(arr, axis=0)
    drawdowns = (running_peaks - arr) / running_peaks
    return np.asarray(np.max(drawdowns, axis=0), dtype=np.float64)


def compute_horizon_var_cvar(
    terminal_values: FloatArray,
    initial_investment: float,
    confidence_level: float = 0.95,
) -> tuple[float, float, float, float]:
    """Compute end-of-horizon VaR and CVaR loss vs. initial investment.

    Returns:
        Tuple of (var_amount, var_pct, cvar_amount, cvar_pct).
    """
    if not math.isfinite(initial_investment) or initial_investment <= 0.0:
        raise ValueError("initial_investment must be finite and strictly positive.")
    if not (0.0 < confidence_level < 1.0):
        raise ValueError("confidence_level must be strictly between 0 and 1.")

    terminals = np.asarray(terminal_values, dtype=np.float64)
    if terminals.ndim != 1 or terminals.size < 1:
        raise ValueError("terminal_values must be a non-empty 1D array.")
    if not bool(np.all(np.isfinite(terminals))):
        raise ValueError("terminal_values must contain only finite values.")

    losses = initial_investment - terminals
    var_amount = float(np.quantile(losses, confidence_level))
    tail_losses = losses[losses >= var_amount]
    cvar_amount = float(np.mean(tail_losses)) if tail_losses.size > 0 else var_amount

    var_pct = var_amount / initial_investment
    cvar_pct = cvar_amount / initial_investment
    return var_amount, var_pct, cvar_amount, cvar_pct


def summarize_simulation(
    price_paths: FloatArray,
    spot_price: float,
    *,
    initial_investment: float = DEFAULT_INITIAL_INVESTMENT,
    target_value: float | None = None,
    confidence_level: float = 0.95,
) -> SimulationSummary:
    """Scale simulated paths and compute summary KPIs and risk snapshot."""
    if target_value is not None and (
        not math.isfinite(target_value) or target_value <= 0.0
    ):
        raise ValueError("target_value must be finite and strictly positive.")

    value_paths = scale_paths_to_value(price_paths, spot_price, initial_investment)
    terminal_values = np.asarray(value_paths[-1, :], dtype=np.float64)
    percentiles = compute_percentile_bands(value_paths)
    max_dds = compute_path_max_drawdowns(value_paths)

    var_amount, var_pct, cvar_amount, cvar_pct = compute_horizon_var_cvar(
        terminal_values,
        initial_investment,
        confidence_level=confidence_level,
    )
    prob_profit = float(np.mean(terminal_values > initial_investment))
    prob_target = (
        None
        if target_value is None
        else float(np.mean(terminal_values >= target_value))
    )

    return SimulationSummary(
        value_paths=value_paths,
        terminal_values=terminal_values,
        initial_investment=initial_investment,
        spot_price=spot_price,
        percentiles=percentiles,
        mean_terminal=float(np.mean(terminal_values)),
        median_terminal=float(np.median(terminal_values)),
        p5_terminal=float(percentiles.p5[-1]),
        p95_terminal=float(percentiles.p95[-1]),
        prob_profit=prob_profit,
        prob_target=prob_target,
        target_value=target_value,
        confidence_level=confidence_level,
        var_amount=var_amount,
        var_pct=var_pct,
        cvar_amount=cvar_amount,
        cvar_pct=cvar_pct,
        median_max_drawdown=float(np.median(max_dds)),
        p95_max_drawdown=float(np.percentile(max_dds, 95.0)),
    )
