# ARCHITECTURE DECISION RECORD (ADR)

## Document Control

| Attribute      | Details                                                           |
| -------------- | ----------------------------------------------------------------- |
| ADR ID         | ADR-0002                                                          |
| Project ID     | PRJ-006                                                           |
| Project Name   | Monte Carlo Simulator                                             |
| Decision Title | Educational Aids, Display Units, and Dark/Light-Safe Visual Layer |
| ADR Version    | 1.0.0                                                             |
| Status         | Accepted                                                          |
| Author         | Agra Yuda                                                         |
| Created Date   | 2026-12-29                                                        |
| Last Updated   | 2026-12-29                                                        |
| Supersedes     | N/A                                                               |
| Superseded By  | N/A                                                               |
| Related ADRs   | ADR-0001                                                          |

---

# 1. Context & Problem Statement

## 1.1. Background

The dashboard targets two distinct audiences simultaneously: technical recruiters/hiring managers evaluating quantitative rigor, and beginners learning probabilistic price forecasting. It will also run on Streamlit Community Cloud's free tier, where users toggle between light and dark themes.

## 1.2. Problem Statement

Without deliberate UX boundaries, Monte Carlo dashboards either overwhelm beginners with raw stochastic notation, confuse users by displaying raw index points (`^JKSE` ~7,000+) alongside stock prices (`AAPL` ~$200) and skewed means, render unreadable white-background annotations in dark mode, or freeze the browser by plotting thousands of overlapping trajectory traces.

## 1.3. Decision Drivers

- Keep UI clean for beginners while preserving quantitative transparency for hiring managers.
- Guarantee readable charts in both light and dark Streamlit themes.
- Ensure smooth browser rendering on free-tier cloud hosting.
- Maintain strict separation between UI prose and calculation modules.

---

# 2. Decision

## 2.1. Selected Decision

1. **Progressive-disclosure educational aids** isolated in `src/monte_carlo_simulator/explanations.py`:
   - Sidebar and KPI tooltips for every parameter and metric.
   - Collapsible chart guides (`st.expander`).
   - Plain-English summary captions emphasizing **median** as the typical outcome (explaining positive log-normal skew when `mean > median`).
   - Dedicated **Glossary & Methodology** tab linking model assumptions and real-world limitations.
2. **Primary display unit:** Scale all charts and KPIs to **Simulated Portfolio Value** (anchored to Initial Investment, default `10,000`), showing underlying asset price in hover tooltips / secondary captions and currency code from `yfinance` when available.
3. **Dark/light-safe Plotly styling:** Use translucent neutral annotation fills (e.g., `rgba(128,128,128,0.12)`) rather than hardcoded white backgrounds, and pair colors with explicit labels/markers.
4. **Capped rendering:** Allow up to `10,000` simulated paths in NumPy, while capping overlaid individual trajectory traces on the fan chart at **`100`** (default `25`).

## 2.2. Decision Rationale

- **Simulated Portfolio Value** reads identically whether a user inspects `^JKSE`, `^GSPC`, `BBCA.JK`, or `AAPL`.
- **Capping plotted trajectories** keeps browser DOM/WebGL payload tiny while summary bands (P5–P95) and histogram bins still reflect 100% of simulated paths.
- **Translucent neutral annotations** prevent the dark-mode contrast defect encountered in earlier portfolio dashboards.
- **Isolating copy in `explanations.py`** keeps `app.py` readable and calculation modules free of prose.

## 2.3. Alternatives Considered

| Alternative                     | Advantages                  | Disadvantages                                                    | Reason for Selection / Rejection          |
| ------------------------------- | --------------------------- | ---------------------------------------------------------------- | ----------------------------------------- |
| Raw asset price as primary unit | Shows direct quote level    | Confusing scale across indices vs. stocks vs. initial investment | Rejected — kept in hover/caption instead. |
| Plot all simulated paths        | Shows every draw            | Freezes browser and turns chart into unreadable solid blob       | Rejected — capped at 100 overlays.        |
| Hardcoded white Plotly boxes    | High contrast in light mode | Breaks readability in Streamlit dark mode                        | Rejected — use translucent neutral fills. |

---

# 3. Consequences

- **Positive:** Intuitive across asset classes, legible in both themes, responsive on free-tier hosting, and clean recruiter-facing separation of concerns.
- **Trade-offs:** Slight extra effort keeping `explanations.py` synchronized whenever controls or metrics change.

---

# 4. Validation & Review

- Manually verify all Plotly annotations, legends, and markers in both Streamlit **Light** and **Dark** themes.
- Verify fan-chart responsiveness at `n_paths = 10,000` and `n_sample_paths = 100`.
- Revisit only if multi-asset portfolio or animation features are introduced in v2.

---

# 5. References & Revision History

- `docs/PROJECT_CODING_STANDARDS.md`
- `docs/PROJECT_SPECIFICATION.md`

| Version | Date       | Author    | Description          |
| ------- | ---------- | --------- | -------------------- |
| 1.0.0   | 2026-12-29 | Agra Yuda | Initial accepted ADR |
