"""Download monthly series from the TCMB EVDS API.

The API key is sent in the ``key`` HTTP header, as EVDS requires. Get a free key at
https://evds2.tcmb.gov.tr (Profile > API Key) and set it as ``EVDS_API_KEY``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://evds2.tcmb.gov.tr/service/evds/"
SERIES_FILE = Path(__file__).with_name("series.json")
MAX_STALENESS_DAYS = 100  # a monthly series older than this is treated as discontinued


class EvdsError(RuntimeError):
    pass


@dataclass(frozen=True)
class Series:
    name: str   # column name used in this project, e.g. "cpi"
    code: str   # EVDS series code, e.g. "TP.FG.J0"
    label: str


def load_series(path: str | Path = SERIES_FILE) -> list[Series]:
    raw = json.loads(Path(path).read_text())
    return [Series(name, v["code"], v["label"]) for name, v in raw.items()]


def _col(code: str) -> str:
    return code.replace(".", "_")


def _parse_month(value: str) -> pd.Timestamp:
    # EVDS monthly dates look like "2014-1" or "2014-12".
    year, month = str(value).split("-")[:2]
    return pd.Timestamp(year=int(year), month=int(month), day=1)


def parse_response(payload: dict, series: list[Series]) -> pd.DataFrame:
    items = payload.get("items") or []
    if not items:
        raise EvdsError("EVDS returned no rows. Check the series codes and date range.")
    rows = []
    for item in items:
        row = {"date": _parse_month(item["Tarih"])}
        for s in series:
            v = item.get(_col(s.code))
            row[s.name] = pd.to_numeric(v, errors="coerce") if v not in (None, "") else None
        rows.append(row)
    df = pd.DataFrame(rows).set_index("date").sort_index()
    return df.astype(float)


def check_fresh(df: pd.DataFrame, series: list[Series], today: date | None = None) -> None:
    """Fail loudly if a series is empty or stopped updating (e.g. replaced by a new code)."""
    today = pd.Timestamp(today or date.today())
    problems = []
    for s in series:
        last = df[s.name].last_valid_index()
        if last is None:
            problems.append(f"{s.name} ({s.code}): no data")
        elif (today - last).days > MAX_STALENESS_DAYS:
            problems.append(f"{s.name} ({s.code}): last value {last:%Y-%m}, series may be "
                            "discontinued; update its code in tcmb_macro/series.json")
    if problems:
        raise EvdsError("Stale or missing series:\n  " + "\n  ".join(problems))


def fetch(api_key: str, start: str = "01-01-2013", end: str | None = None,
          series: list[Series] | None = None, timeout: int = 60) -> pd.DataFrame:
    """Monthly averages for each series between start and end (DD-MM-YYYY)."""
    if not api_key:
        raise EvdsError("EVDS_API_KEY is not set.")
    series = series or load_series()
    end = end or date.today().strftime("%d-%m-%Y")
    codes = "-".join(s.code for s in series)
    aggs = "-".join("avg" for _ in series)
    url = (f"{BASE_URL}series={codes}&startDate={start}&endDate={end}"
           f"&type=json&frequency=5&aggregationTypes={aggs}")
    resp = requests.get(url, headers={"key": api_key}, timeout=timeout)
    if resp.status_code == 403:
        raise EvdsError("EVDS rejected the API key (HTTP 403).")
    resp.raise_for_status()
    try:
        payload = resp.json()
    except ValueError as exc:
        raise EvdsError(f"EVDS did not return JSON: {resp.text[:200]}") from exc
    return parse_response(payload, series)


def save(df: pd.DataFrame, path: str | Path, series: list[Series]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index_label="date", date_format="%Y-%m")
    meta = {
        "source": "TCMB EVDS (evds2.tcmb.gov.tr), monthly averages",
        "downloaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "series": {s.name: {"code": s.code, "label": s.label} for s in series},
        "first": df.index.min().strftime("%Y-%m"),
        "last": df.index.max().strftime("%Y-%m"),
    }
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")


def load(path: str | Path) -> tuple[pd.DataFrame, dict]:
    path = Path(path)
    df = pd.read_csv(path, index_col="date")
    df.index = pd.to_datetime(df.index, format="%Y-%m")
    meta_path = path.with_suffix(".json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return df.astype(float), meta
