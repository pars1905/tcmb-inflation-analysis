![Banner](banner.png)

# 📈 TCMB Inflation & Exchange Rate Analysis

> Time series analysis of Turkey's consumer prices (TÜFE), domestic producer prices (Yİ-ÜFE) and the USD/TRY exchange rate, using official data from the Central Bank of the Republic of Türkiye (TCMB) EVDS system. Data and results refresh automatically every month.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python) ![pandas](https://img.shields.io/badge/pandas-2.0-150458?logo=pandas) ![matplotlib](https://img.shields.io/badge/matplotlib-visualization-orange)
[![Tests](https://github.com/pars1905/tcmb-inflation-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/pars1905/tcmb-inflation-analysis/actions/workflows/tests.yml)
[![Refresh EVDS data](https://github.com/pars1905/tcmb-inflation-analysis/actions/workflows/refresh-data.yml/badge.svg)](https://github.com/pars1905/tcmb-inflation-analysis/actions/workflows/refresh-data.yml)

---

## 📌 Questions

- How has Turkish inflation evolved since 2013, and when did it peak?
- How closely do exchange-rate moves and consumer inflation move together?
- Do producer price changes lead consumer price changes, and by how many months?

## 📈 Results

The section below is **generated from the data**, not written by hand. On the 6th of each month a GitHub Action downloads the latest series from EVDS, saves a snapshot to [`data/macro.csv`](data/macro.csv), redraws the charts and rewrites this section.

<!-- RESULTS:START -->

_Waiting for the first data refresh from TCMB EVDS._

<!-- RESULTS:END -->

---

## 📂 Data

| Series | EVDS code | Notes |
|---|---|---|
| Consumer price index (TÜFE) | `TP.FG.J0` | Index levels; inflation is computed as % change |
| Domestic producer price index (Yİ-ÜFE) | `TP.TUFE1YI.T1` | Index levels |
| USD/TRY | `TP.DK.USD.A.YTL` | CBRT indicative buying rate, monthly average |

Codes live in [`tcmb_macro/series.json`](tcmb_macro/series.json). In January 2026 TÜİK moved CPI to a 2025=100 base; past monthly and annual inflation rates did not change, but EVDS may publish new series codes. If a series stops updating, the refresh **fails with a clear error** instead of silently using old data; update the code in `series.json`.

## 🧮 Method

- **Inflation:** `index_t / index_(t−12) − 1` (year over year) and `index_t / index_(t−1) − 1` (month over month).
- **Annual table:** December y/y, annual-average y/y and average USD/TRY, for complete calendar years only.
- **Correlations:** Pearson correlation on y/y changes, and on month-over-month changes to reduce the effect of shared trends.
- **Lead-lag:** correlation of monthly PPI (or USD/TRY) changes with monthly CPI changes *k* months later, for *k* = 0–12.

These are descriptive statistics; correlation does not establish causation.

## 🚀 Run it yourself

```bash
git clone https://github.com/pars1905/tcmb-inflation-analysis.git
cd tcmb-inflation-analysis
pip install -e .

tcmb-macro --csv data/macro.csv                           # offline, from the saved snapshot
EVDS_API_KEY=your_key tcmb-macro --save data/macro.csv    # fresh download
```

Get a free EVDS API key at [evds2.tcmb.gov.tr](https://evds2.tcmb.gov.tr) (Profile → API Key). The notebook [`tcmb_inflation_analysis.ipynb`](tcmb_inflation_analysis.ipynb) walks through the same analysis step by step.

## 📁 Repository structure

```
tcmb_macro/            Package: EVDS client, analysis, charts, README report, CLI
tests/                 Offline unit tests
data/macro.csv         Latest EVDS snapshot (+ macro.json metadata)
results/               Charts and annual.csv from the latest run
tcmb_inflation_analysis.ipynb
.github/workflows/     tests.yml, refresh-data.yml (monthly)
```

---

## 👤 Author

**Osman Manay** — Applied Economist & Data Analyst
[LinkedIn](https://linkedin.com/in/osman-m-48b3171ba) · [GitHub](https://github.com/pars1905)

*Data source: Central Bank of the Republic of Türkiye (TCMB), Electronic Data Delivery System (EVDS).*
