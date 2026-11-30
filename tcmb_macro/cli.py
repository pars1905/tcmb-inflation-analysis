"""tcmb-macro: download TCMB EVDS data and regenerate the analysis.

    EVDS_API_KEY=... tcmb-macro --save data/macro.csv --update-readme README.md
    tcmb-macro --csv data/macro.csv            # offline, from the saved snapshot
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import evds
from .analysis import annual_table, findings
from .plots import plot_all
from .report import results_markdown, update_readme


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tcmb-macro", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", help="Use a saved CSV snapshot instead of calling EVDS.")
    p.add_argument("--save", help="Save downloaded data to this CSV (+ .json metadata).")
    p.add_argument("--start", default="01-01-2013", help="Start date DD-MM-YYYY (default 01-01-2013).")
    p.add_argument("--out", default="results", help="Folder for charts and annual.csv.")
    p.add_argument("--update-readme", metavar="README")
    args = p.parse_args(argv)

    try:
        if args.csv:
            df, meta = evds.load(args.csv)
        else:
            series = evds.load_series()
            df = evds.fetch(os.environ.get("EVDS_API_KEY", ""), start=args.start, series=series)
            evds.check_fresh(df, series)
            if args.save:
                evds.save(df, args.save, series)
                _, meta = evds.load(args.save)
            else:
                meta = {"series": {s.name: {"code": s.code} for s in series}}
    except evds.EvdsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    df = df.dropna(how="all")
    f = findings(df)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    annual_table(df).round(2).to_csv(out / "annual.csv", index_label="year")
    plot_all(df, f, out)

    print(f"Data {f.first:%Y-%m} to {df.index.max():%Y-%m}")
    print(f"Latest CPI y/y {f.latest_cpi_yoy:.1f}% ({f.last:%Y-%m}); peak {f.peak_cpi_yoy:.1f}% "
          f"({f.peak_cpi_date:%Y-%m})")
    print(f"corr y/y CPI vs USD/TRY {f.corr_yoy_cpi_fx:.2f}; PPI->CPI best lag {f.best_lag} "
          f"(r={f.best_lag_corr:.2f})")
    if args.update_readme:
        changed = update_readme(args.update_readme, results_markdown(df, f, meta, args.out))
        print(f"README {'updated' if changed else 'unchanged'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
