"""Charts built from the downloaded data. Every chart states its source and period."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .analysis import Findings, annual_table, yoy  # noqa: E402

RED, ORANGE, BLUE, GREY = "#b91c1c", "#c2410c", "#1d4ed8", "#6b7280"


def _style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.3, "figure.facecolor": "white",
    })


def _save(fig, out: Path, name: str, caption: str) -> Path:
    fig.text(0.99, 0.005, caption, ha="right", va="bottom", fontsize=8, color=GREY)
    path = out / name
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_all(df: pd.DataFrame, f: Findings, out: Path) -> list[Path]:
    _style()
    out.mkdir(parents=True, exist_ok=True)
    y = yoy(df).dropna(how="all")
    cap = f"Source: TCMB EVDS · monthly · {y.index.min():%Y-%m} to {y.index.max():%Y-%m}"
    paths = []

    fig, axes = plt.subplots(3, 1, figsize=(13, 11), sharex=True)
    axes[0].plot(y.index, y["cpi"], color=RED, lw=2)
    axes[0].set_title("Consumer prices (TÜFE), % change year over year")
    axes[1].plot(y.index, y["ppi"], color=ORANGE, lw=2)
    axes[1].set_title("Domestic producer prices (Yİ-ÜFE), % change year over year")
    axes[2].plot(df.index, df["usdtry"], color=BLUE, lw=2)
    axes[2].set_title("USD/TRY, monthly average")
    axes[0].annotate(f"Peak {f.peak_cpi_yoy:.1f}%\n{f.peak_cpi_date:%b %Y}",
                     (f.peak_cpi_date, f.peak_cpi_yoy), xytext=(15, -10),
                     textcoords="offset points", fontsize=9)
    fig.tight_layout()
    paths.append(_save(fig, out, "grafik1_trend.png", cap))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    sc = axes[0].scatter(y["usdtry"], y["cpi"], c=y.index.year, cmap="viridis", s=22)
    axes[0].set_xlabel("USD/TRY, % change y/y")
    axes[0].set_ylabel("CPI, % change y/y")
    axes[0].set_title(f"CPI vs USD/TRY (y/y), r = {f.corr_yoy_cpi_fx:.2f}")
    fig.colorbar(sc, ax=axes[0], label="Year")
    lags = f.ppi_cpi_lags
    axes[1].bar(lags.index, lags.values, color=[RED if k == f.best_lag else GREY for k in lags.index])
    axes[1].set_xlabel("Months PPI leads CPI")
    axes[1].set_ylabel("Correlation of monthly changes")
    axes[1].set_title("Does PPI lead CPI?")
    axes[1].axhline(0, color="black", lw=0.8)
    fig.tight_layout()
    paths.append(_save(fig, out, "grafik2_korelasyon.png", cap))

    a = annual_table(df)
    fig, ax = plt.subplots(figsize=(13, 5.5))
    w = 0.38
    ax.bar(a.index - w / 2, a["cpi_dec_yoy"], w, color=RED, label="CPI (Dec, y/y %)")
    ax.bar(a.index + w / 2, a["ppi_dec_yoy"], w, color=ORANGE, label="PPI (Dec, y/y %)")
    ax.set_ylabel("%")
    ax2 = ax.twinx()
    ax2.plot(a.index, a["usdtry_avg"], color=BLUE, marker="o", lw=2, label="USD/TRY (annual avg)")
    ax2.set_ylabel("USD/TRY")
    ax2.grid(False)
    lines = ax.get_legend_handles_labels()
    lines2 = ax2.get_legend_handles_labels()
    ax.legend(lines[0] + lines2[0], lines[1] + lines2[1], loc="upper left")
    ax.set_title("Annual inflation and the exchange rate")
    ax.set_xticks(a.index)
    fig.tight_layout()
    paths.append(_save(fig, out, "grafik3_dashboard.png", cap))
    return paths
