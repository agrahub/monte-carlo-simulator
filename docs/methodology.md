# Methodology & Mathematical Reference

This document details the exact formulas, simulation models, risk snapshot definitions, and known limitations implemented in **Monte Carlo Simulator** (`monte-carlo-simulator`).

---

## 1. Data Ingestion & Log Returns (`data.py`)

- **Price Basis:** User-selectable `Adj Close` (default) or raw `Close`.
- **Resampling:** Daily (`D`, original trading days), Weekly (`W-FRI`, `.last()`), Monthly (`ME`, `.last()`).
- **Annualization Factor ($N$):** `252` (Daily), `52` (Weekly), `12` (Monthly), with a user toggle for `365` (for crypto / 24-7 markets).
- **Standardized Contract:** Sorted, timezone-naive `DatetimeIndex` named `Date`, one numeric column named after the ticker.
- **Log Returns:**
  $$r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$$
  Requires strictly positive prices ($P_t > 0$).

---

## 2. Parameter Estimation (`models.py`)

From historical period log returns $\{r_1, \dots, r_n\}$ with sample mean $\bar{r}$ and sample standard deviation $s_r$ (`ddof=1`):

- **Annualized Volatility ($\hat{\sigma}$):**
  $$\hat{\sigma} = s_r \sqrt{N}$$
- **Annualized Log-Return Mean ($m_{\text{ann}}$):**
  $$m_{\text{ann}} = \bar{r} \cdot N$$
- **Itô-Adjusted Annualized Drift ($\hat{\mu}$):**
  $$\hat{\mu} = m_{\text{ann}} + \frac{1}{2}\hat{\sigma}^2$$
- **Student-t Degrees of Freedom ($\hat{\nu}$):** Fitted via MLE (`scipy.stats.t.fit`) on standardized log returns and clamped to $\nu \ge 3.0$ to ensure finite variance and prevent numerical overflow.

When **Manual Override** is enabled (parametric models only), user-supplied annualized $\mu$, $\sigma$, and $\nu$ replace historical estimates. Anchor price $S_0$ always comes from the latest fetched observation.

---

## 3. Simulation Models (`models.py`)

All paths are generated in vectorized NumPy using `rng = np.random.default_rng(seed)` over step size $\Delta t = 1 / N$ for $H$ horizon steps and $M$ paths:

### 3.1 Geometric Brownian Motion (GBM — Default)

$$S_{t+\Delta t} = S_t \exp\left[\left(\mu - \frac{1}{2}\sigma^2\right)\Delta t + \sigma \sqrt{\Delta t}\, Z\right], \qquad Z \sim \mathcal{N}(0, 1)$$

### 3.2 Historical Bootstrapping (i.i.d.)

Draws period log returns $r^*$ uniformly with replacement directly from historical $\{r_1, \dots, r_n\}$:

$$S_{t+\Delta t} = S_t \exp(r^*)$$

Preserves empirical skewness and fat tails from the chosen lookback window; Manual Override is disabled in this mode.

### 3.3 Student-t Shocks (Variance-Scaled)

Replaces standard normal innovations with standardized Student-t draws ($\nu \ge 3.0$) scaled to unit variance so $\sigma$ matches GBM apples-to-apples:

$$Z_t = T_\nu \sqrt{\frac{\nu - 2}{\nu}}, \qquad S_{t+\Delta t} = S_t \exp\left[\left(\mu - \frac{1}{2}\sigma^2\right)\Delta t + \sigma \sqrt{\Delta t}\, Z_t\right]$$

---

## 4. Portfolio Scaling & Summary Metrics (`metrics.py`)

Simulated asset prices are scaled to **Simulated Portfolio Value** using Initial Investment $V_0$:

$$V_t = V_0 \cdot \frac{S_t}{S_0}$$

- **Percentile Bands:** Step-wise P5, P25, P50 (median), P75, P95 across all $M$ paths.
- **Terminal Moments:** Mean $\bar{V}_T$ and Median $\tilde{V}_T$ (emphasized because log-normal skew pushes $\bar{V}_T > \tilde{V}_T$ over long horizons).
- **Probabilities:** $\mathbb{P}(V_T > V_0)$ (profit) and $\mathbb{P}(V_T \ge V_{\text{target}})$ (optional target).
- **Path Maximum Drawdown:** Along each path, $\text{MDD}_j = \max_t \left(\frac{\max_{u \le t} V_{u,j} - V_{t,j}}{\max_{u \le t} V_{u,j}}\right)$, summarized by the median and 95th percentile across paths.
- **Lightweight Horizon-End VaR & CVaR Snapshot:** Using terminal loss $L_j = V_0 - V_{T,j}$ at confidence level $c \in \{0.90, 0.95, 0.99\}$:
  - $\text{VaR}_c = \text{Quantile}_c(L)$
  - $\text{CVaR}_c = \mathbb{E}[L \mid L \ge \text{VaR}_c]$
    Reported as positive loss amounts (and percentages of $V_0$). _Note: Comprehensive multi-method VaR and backtesting are deferred to the planned standalone VaR project._

---

## 5. Known Limitations

- **Constant Volatility:** Parametric models assume fixed $\sigma$ over the entire horizon (no volatility clustering or regime shifts).
- **i.i.d. Independence:** Both parametric shocks and i.i.d. bootstrapping assume period returns are independent over time.
- **No Jumps:** Extreme overnight shocks/gaps are not explicitly modeled (jump-diffusion is v2 backlog).
- **Single-Asset Scope:** Does not model portfolio diversification or cross-asset correlation.
- **Backward-Looking:** Historical parameters do not predict future structural regime changes.
- **Not Investment Advice:** Strictly educational and analytical.

---

## 6. References

1. Hull, J. C. — _Options, Futures, and Other Derivatives_.
2. Glasserman, P. — _Monte Carlo Methods in Financial Engineering_.
3. NumPy `np.random.Generator` — https://numpy.org/doc/stable/reference/random/generator.html
4. `scipy.stats.t` — https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.t.html
5. `yfinance` — https://ranaroussi.github.io/yfinance/
