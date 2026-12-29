"""Parameter estimation and vectorized Monte Carlo path simulation models."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy import stats

SimulationModel = Literal["gbm", "bootstrap", "student_t"]
ParameterMode = Literal["auto", "manual"]

MIN_STUDENT_T_DF = 3.0
DEFAULT_FALLBACK_DF = 30.0
MAX_PATHS = 10_000
_MAX_LOG_CUMSUM = 700.0  # Guards float64 np.exp against overflow (~709.78 limit).

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class EstimatedParams:
    """Annualized model parameters derived from history or manual override.

    Attributes:
        mu: Annualized Itô-adjusted drift (decimal, e.g. 0.10 for 10%/yr).
        sigma: Annualized volatility (decimal, >= 0.0).
        log_mean_annual: Annualized arithmetic mean of log returns (mu - 0.5*sigma^2).
        df_t: Student-t degrees of freedom (>= MIN_STUDENT_T_DF).
        periods_per_year: Annualization factor used for estimation and stepping.
    """

    mu: float
    sigma: float
    log_mean_annual: float
    df_t: float
    periods_per_year: int


@dataclass(frozen=True)
class SimulationResult:
    """Container for simulated asset price trajectories.

    Attributes:
        paths: Array of shape (horizon_steps + 1, n_paths) starting at spot_price.
        model: Simulation model used ("gbm", "bootstrap", or "student_t").
        params: Parameters used to generate the paths.
        spot_price: Starting anchor price (S_0 > 0).
        horizon_steps: Number of simulated future periods.
        n_paths: Number of simulated trajectories.
        seed: RNG seed used (None if unseeded).
    """

    paths: FloatArray
    model: SimulationModel
    params: EstimatedParams
    spot_price: float
    horizon_steps: int
    n_paths: int
    seed: int | None


def _extract_returns_array(log_returns: pd.Series | pd.DataFrame) -> FloatArray:
    """Convert a 1-column DataFrame or Series of log returns to a clean 1D array."""
    if isinstance(log_returns, pd.DataFrame):
        if log_returns.shape[1] != 1:
            raise ValueError(
                "Expected single-asset log returns with exactly 1 column "
                f"(got {log_returns.shape[1]})."
            )
        raw = log_returns.iloc[:, 0].to_numpy(dtype=np.float64)
    else:
        raw = log_returns.to_numpy(dtype=np.float64)

    arr = raw[np.isfinite(raw)]
    if arr.size < 2:
        raise ValueError(
            f"At least 2 finite log-return observations are required (got {arr.size})."
        )
    return arr


def _fit_student_t_df(returns: FloatArray, sigma_period: float) -> float:
    """Fit Student-t degrees of freedom via MLE with safe lower clamp >= 3.0."""
    if sigma_period <= 1e-12:
        return DEFAULT_FALLBACK_DF
    standardized = (returns - float(np.mean(returns))) / sigma_period
    try:
        df_raw, _, _ = stats.t.fit(standardized)
        df_val = float(df_raw)
    except Exception:
        return DEFAULT_FALLBACK_DF

    if not math.isfinite(df_val):
        return DEFAULT_FALLBACK_DF
    return max(df_val, MIN_STUDENT_T_DF)


def estimate_parameters(
    log_returns: pd.Series | pd.DataFrame,
    periods_per_year: int,
) -> EstimatedParams:
    """Estimate annualized drift, volatility, and Student-t df from log returns."""
    if periods_per_year < 1:
        raise ValueError("periods_per_year must be at least 1.")

    arr = _extract_returns_array(log_returns)
    mean_period = float(np.mean(arr))
    sigma_period = float(np.std(arr, ddof=1))

    log_mean_annual = mean_period * periods_per_year
    sigma = sigma_period * math.sqrt(periods_per_year)
    mu = log_mean_annual + 0.5 * sigma * sigma
    df_t = _fit_student_t_df(arr, sigma_period)

    return EstimatedParams(
        mu=mu,
        sigma=sigma,
        log_mean_annual=log_mean_annual,
        df_t=df_t,
        periods_per_year=periods_per_year,
    )


def resolve_parameters(
    log_returns: pd.Series | pd.DataFrame,
    periods_per_year: int,
    *,
    model: SimulationModel = "gbm",
    parameter_mode: ParameterMode = "auto",
    manual_mu: float | None = None,
    manual_sigma: float | None = None,
    manual_df_t: float | None = None,
) -> EstimatedParams:
    """Resolve effective parameters from historical data or manual overrides."""
    estimated = estimate_parameters(log_returns, periods_per_year)
    if parameter_mode == "auto" or model == "bootstrap":
        return estimated

    mu = estimated.mu if manual_mu is None else float(manual_mu)
    sigma = estimated.sigma if manual_sigma is None else float(manual_sigma)
    df_t = estimated.df_t if manual_df_t is None else float(manual_df_t)

    if not math.isfinite(mu):
        raise ValueError("Annualized drift (mu) must be finite.")
    if not math.isfinite(sigma) or sigma < 0.0:
        raise ValueError("Annualized volatility (sigma) must be finite and >= 0.")
    if not math.isfinite(df_t) or df_t < MIN_STUDENT_T_DF:
        raise ValueError(
            f"Student-t degrees of freedom must be finite and >= {MIN_STUDENT_T_DF}."
        )

    log_mean_annual = mu - 0.5 * sigma * sigma
    return EstimatedParams(
        mu=mu,
        sigma=sigma,
        log_mean_annual=log_mean_annual,
        df_t=df_t,
        periods_per_year=periods_per_year,
    )


def simulate_paths(
    spot_price: float,
    log_returns: pd.Series | pd.DataFrame,
    *,
    horizon_steps: int,
    n_paths: int = 1_000,
    periods_per_year: int = 252,
    model: SimulationModel = "gbm",
    parameter_mode: ParameterMode = "auto",
    manual_mu: float | None = None,
    manual_sigma: float | None = None,
    manual_df_t: float | None = None,
    seed: int | None = None,
) -> SimulationResult:
    """Simulate vectorized single-asset future price paths.

    Args:
        spot_price: Positive anchor price (S_0).
        log_returns: Historical period decimal log returns (Series or 1-col DataFrame).
        horizon_steps: Number of future steps to simulate (>= 1).
        n_paths: Number of simulated trajectories (1 to MAX_PATHS).
        periods_per_year: Annualization factor (e.g. 252, 52, 12, or 365).
        model: Simulation model ("gbm", "bootstrap", or "student_t").
        parameter_mode: "auto" (historical estimate) or "manual" override.
        manual_mu: Optional annualized drift override (parametric models only).
        manual_sigma: Optional annualized volatility override (parametric models only).
        manual_df_t: Optional Student-t df override (>= 3.0).
        seed: Optional integer seed for reproducible np.random.Generator draws.

    Returns:
        SimulationResult containing paths of shape (horizon_steps + 1, n_paths).
    """
    if not math.isfinite(spot_price) or spot_price <= 0.0:
        raise ValueError("spot_price must be finite and strictly positive.")
    if horizon_steps < 1:
        raise ValueError("horizon_steps must be at least 1.")
    if not (1 <= n_paths <= MAX_PATHS):
        raise ValueError(f"n_paths must be between 1 and {MAX_PATHS} (got {n_paths}).")

    params = resolve_parameters(
        log_returns,
        periods_per_year,
        model=model,
        parameter_mode=parameter_mode,
        manual_mu=manual_mu,
        manual_sigma=manual_sigma,
        manual_df_t=manual_df_t,
    )
    rng = np.random.default_rng(seed)
    dt = 1.0 / periods_per_year
    drift_step = (params.mu - 0.5 * params.sigma * params.sigma) * dt
    vol_step = params.sigma * math.sqrt(dt)

    if model == "gbm":
        shocks = rng.standard_normal(size=(horizon_steps, n_paths))
        step_log_returns = drift_step + vol_step * shocks
    elif model == "bootstrap":
        historical = _extract_returns_array(log_returns)
        step_log_returns = rng.choice(
            historical,
            size=(horizon_steps, n_paths),
            replace=True,
        ).astype(np.float64)
    elif model == "student_t":
        scale = math.sqrt((params.df_t - 2.0) / params.df_t)
        shocks = rng.standard_t(df=params.df_t, size=(horizon_steps, n_paths)) * scale
        step_log_returns = drift_step + vol_step * shocks
    else:
        raise ValueError(f"Unsupported simulation model: {model!r}.")

    cum_log_returns = np.cumsum(step_log_returns, axis=0)
    cum_log_returns = np.clip(cum_log_returns, -_MAX_LOG_CUMSUM, _MAX_LOG_CUMSUM)

    paths = np.empty((horizon_steps + 1, n_paths), dtype=np.float64)
    paths[0, :] = spot_price
    paths[1:, :] = spot_price * np.exp(cum_log_returns)

    return SimulationResult(
        paths=paths,
        model=model,
        params=params,
        spot_price=spot_price,
        horizon_steps=horizon_steps,
        n_paths=n_paths,
        seed=seed,
    )
