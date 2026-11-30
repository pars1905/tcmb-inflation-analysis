"""Inflation and exchange-rate statistics computed from monthly index levels."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


def yoy(df: pd.DataFrame) -> pd.DataFrame:
    """Year-over-year % change of each monthly series."""
    return df.pct_change(12, fill_method=None) * 100


def mom(df: pd.DataFrame) -> pd.DataFrame:
    """Month-over-month % change."""
    return df.pct_change(fill_method=None) * 100


def annual_table(df: pd.DataFrame) -> pd.DataFrame:
    """Per calendar year: December y/y inflation, annual-average inflation, average USD/TRY.

    Only complete years (12 months of data) are included.
    """
    counts = df["cpi"].groupby(df.index.year).count()
    full_years = counts[counts == 12].index
    avg = df.groupby(df.index.year).mean().loc[full_years]
    dec = df[df.index.month == 12]
    dec.index = dec.index.year
    out = pd.DataFrame({
        "cpi_dec_yoy": dec["cpi"].pct_change(fill_method=None) * 100,
        "cpi_avg_yoy": avg["cpi"].pct_change(fill_method=None) * 100,
        "ppi_dec_yoy": dec["ppi"].pct_change(fill_method=None) * 100,
        "usdtry_avg": avg["usdtry"],
        "usdtry_avg_change": avg["usdtry"].pct_change(fill_method=None) * 100,
    })
    return out.loc[out.index.isin(full_years)].dropna(subset=["cpi_dec_yoy"])


def lead_lag(leader: pd.Series, follower: pd.Series, max_lag: int = 12) -> pd.Series:
    """Correlation between leader shifted k months forward and follower, k = 0..max_lag.

    Uses month-over-month changes so that shared trends do not inflate the correlation.
    """
    a, b = leader.dropna(), follower.dropna()
    return pd.Series({k: b.corr(a.shift(k)) for k in range(max_lag + 1)}, name="corr")


@dataclass
class Findings:
    first: pd.Timestamp
    last: pd.Timestamp
    latest_cpi_yoy: float
    latest_ppi_yoy: float
    peak_cpi_yoy: float
    peak_cpi_date: pd.Timestamp
    corr_yoy_cpi_fx: float          # correlation of y/y CPI with y/y USD/TRY change
    corr_mom_cpi_fx: float          # same on monthly changes (less trend-driven)
    ppi_cpi_lags: pd.Series         # m/m PPI leading m/m CPI by k months
    best_lag: int
    best_lag_corr: float
    fx_cpi_lags: pd.Series
    fx_best_lag: int
    fx_best_lag_corr: float


def findings(df: pd.DataFrame) -> Findings:
    y = yoy(df)
    m = mom(df)
    cpi_y = y["cpi"].dropna()
    ppi_lags = lead_lag(m["ppi"], m["cpi"])
    fx_lags = lead_lag(m["usdtry"], m["cpi"])
    return Findings(
        first=df.index.min(),
        last=cpi_y.index.max(),
        latest_cpi_yoy=float(cpi_y.iloc[-1]),
        latest_ppi_yoy=float(y["ppi"].dropna().iloc[-1]),
        peak_cpi_yoy=float(cpi_y.max()),
        peak_cpi_date=cpi_y.idxmax(),
        corr_yoy_cpi_fx=float(y["cpi"].corr(y["usdtry"])),
        corr_mom_cpi_fx=float(m["cpi"].corr(m["usdtry"])),
        ppi_cpi_lags=ppi_lags,
        best_lag=int(ppi_lags.idxmax()),
        best_lag_corr=float(ppi_lags.max()),
        fx_cpi_lags=fx_lags,
        fx_best_lag=int(fx_lags.idxmax()),
        fx_best_lag_corr=float(fx_lags.max()),
    )
