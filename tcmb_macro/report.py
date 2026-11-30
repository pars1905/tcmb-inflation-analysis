"""README results section generated from the data."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .analysis import Findings, annual_table

START = "<!-- RESULTS:START -->"
END = "<!-- RESULTS:END -->"


def _strength(r: float) -> str:
    a = abs(r)
    return "strong" if a >= 0.7 else "moderate" if a >= 0.4 else "weak"


def results_markdown(df: pd.DataFrame, f: Findings, meta: dict, fig_dir: str = "results") -> str:
    a = annual_table(df)
    codes = ", ".join(f"`{v['code']}`" for v in meta.get("series", {}).values())
    lines = [
        START, "",
        "_This section is generated from the data by `tcmb-macro`; do not edit by hand._", "",
        f"**Data:** TCMB EVDS monthly series ({codes}), {f.first:%B %Y} to {df.index.max():%B %Y}."
        + (f" Downloaded {meta['downloaded_at']}." if meta.get("downloaded_at") else ""), "",
        "**Key findings:**", "",
        f"1. **Latest annual inflation:** CPI {f.latest_cpi_yoy:.1f}% and PPI {f.latest_ppi_yoy:.1f}% "
        f"year over year in {f.last:%B %Y}.",
        f"2. **Peak:** CPI inflation peaked at {f.peak_cpi_yoy:.1f}% in {f.peak_cpi_date:%B %Y}.",
        f"3. **Exchange rate link:** the y/y change in USD/TRY and y/y CPI inflation have a "
        f"{_strength(f.corr_yoy_cpi_fx)} correlation (r = {f.corr_yoy_cpi_fx:.2f}). On monthly changes, "
        f"which remove shared trends, the same-month correlation is {f.corr_mom_cpi_fx:.2f}; it is "
        f"highest ({f.fx_best_lag_corr:.2f}) when the exchange rate leads by {f.fx_best_lag} month(s).",
        f"4. **PPI → CPI:** monthly PPI changes are most correlated with CPI changes "
        f"{f.best_lag} month(s) later (r = {f.best_lag_corr:.2f}).",
        "",
        "Correlation does not prove causation; these are descriptive statistics.", "",
        "| Year | CPI, Dec y/y | CPI, annual avg | PPI, Dec y/y | USD/TRY avg | USD/TRY change |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for year, r in a.iterrows():
        avg = "" if pd.isna(r["cpi_avg_yoy"]) else f"{r['cpi_avg_yoy']:.1f}%"
        fx = "" if pd.isna(r["usdtry_avg_change"]) else f"{r['usdtry_avg_change']:+.1f}%"
        lines.append(f"| {year} | {r['cpi_dec_yoy']:.1f}% | {avg} | {r['ppi_dec_yoy']:.1f}% | "
                     f"{r['usdtry_avg']:.2f} | {fx} |")
    lines += [
        "",
        f"![Trend]({fig_dir}/grafik1_trend.png)",
        "",
        f"![Correlation]({fig_dir}/grafik2_korelasyon.png)",
        "",
        f"![Annual dashboard]({fig_dir}/grafik3_dashboard.png)",
        "", END,
    ]
    return "\n".join(lines)


def update_readme(path: str | Path, block: str) -> bool:
    path = Path(path)
    text = path.read_text()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise ValueError(f"{path} has no results markers.")
    new = pattern.sub(lambda _: block, text)
    if new != text:
        path.write_text(new)
        return True
    return False
