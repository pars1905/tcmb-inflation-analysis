import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from tcmb_macro import cli, evds
from tcmb_macro.analysis import annual_table, findings, lead_lag, yoy
from tcmb_macro.report import END, START, update_readme

SERIES = [evds.Series("cpi", "TP.A", "a"), evds.Series("ppi", "TP.B", "b"),
          evds.Series("usdtry", "TP.C", "c")]


def fake_levels(months=72, seed=1):
    """Index levels where PPI leads CPI by 2 months and USD/TRY moves with CPI."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2019-01-01", periods=months, freq="MS")
    ppi_m = rng.normal(2.0, 1.0, months + 2)
    cpi_m = ppi_m[:-2] * 0.8 + rng.normal(0.3, 0.2, months)
    fx_m = cpi_m + rng.normal(0, 0.5, months)
    return pd.DataFrame({
        "cpi": 100 * np.cumprod(1 + cpi_m / 100),
        "ppi": 100 * np.cumprod(1 + ppi_m[2:] / 100),
        "usdtry": 5 * np.cumprod(1 + fx_m / 100),
    }, index=idx)


class EvdsTests(unittest.TestCase):
    def test_parse_response(self):
        payload = {"items": [
            {"Tarih": "2024-2", "TP_A": "110.5", "TP_B": "200", "TP_C": None},
            {"Tarih": "2024-1", "TP_A": "100", "TP_B": "190", "TP_C": "30.1"},
        ]}
        df = evds.parse_response(payload, SERIES)
        self.assertEqual(list(df.index), [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")])
        self.assertEqual(df.loc["2024-02-01", "cpi"], 110.5)
        self.assertTrue(np.isnan(df.loc["2024-02-01", "usdtry"]))

    def test_empty_response_raises(self):
        with self.assertRaises(evds.EvdsError):
            evds.parse_response({"items": []}, SERIES)

    def test_check_fresh_flags_discontinued_series(self):
        df = fake_levels()  # ends 2024-12
        with self.assertRaises(evds.EvdsError) as ctx:
            evds.check_fresh(df, SERIES, today=date(2026, 11, 30))
        self.assertIn("discontinued", str(ctx.exception))
        evds.check_fresh(df, SERIES, today=date(2025, 1, 15))

    def test_fetch_sends_key_header_and_builds_url(self):
        resp = mock.Mock(status_code=200)
        resp.json.return_value = {"items": [{"Tarih": "2025-1", "TP_A": "1", "TP_B": "2", "TP_C": "3"}]}
        with mock.patch.object(evds.requests, "get", return_value=resp) as get:
            evds.fetch("secret", start="01-01-2020", end="01-02-2025", series=SERIES)
        url = get.call_args.args[0]
        self.assertIn("series=TP.A-TP.B-TP.C", url)
        self.assertIn("frequency=5", url)
        self.assertIn("aggregationTypes=avg-avg-avg", url)
        self.assertNotIn("secret", url)
        self.assertEqual(get.call_args.kwargs["headers"], {"key": "secret"})

    def test_missing_key(self):
        with self.assertRaises(evds.EvdsError):
            evds.fetch("", series=SERIES)

    def test_default_series_file(self):
        names = [s.name for s in evds.load_series()]
        self.assertEqual(names, ["cpi", "ppi", "usdtry"])

    def test_save_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "m.csv"
            evds.save(fake_levels(), p, SERIES)
            df, meta = evds.load(p)
            self.assertEqual(len(df), 72)
            self.assertEqual(meta["series"]["cpi"]["code"], "TP.A")
            self.assertAlmostEqual(df["cpi"].iloc[-1], fake_levels()["cpi"].iloc[-1], places=6)


class AnalysisTests(unittest.TestCase):
    def test_yoy(self):
        idx = pd.date_range("2020-01-01", periods=13, freq="MS")
        df = pd.DataFrame({"cpi": [100.0] * 12 + [150.0]}, index=idx)
        self.assertAlmostEqual(yoy(df)["cpi"].iloc[-1], 50.0)

    def test_lead_lag_finds_known_lag(self):
        df = fake_levels(months=120)
        lags = lead_lag(df["ppi"].pct_change(), df["cpi"].pct_change())
        self.assertEqual(int(lags.idxmax()), 2)

    def test_annual_table_uses_complete_years_only(self):
        df = fake_levels(months=50)  # 2019..2023-02
        a = annual_table(df)
        self.assertEqual(list(a.index), [2020, 2021, 2022])
        dec = df[df.index.month == 12]["cpi"]
        self.assertAlmostEqual(a.loc[2020, "cpi_dec_yoy"], (dec.iloc[1] / dec.iloc[0] - 1) * 100)

    def test_findings(self):
        f = findings(fake_levels(months=120))
        self.assertEqual(f.best_lag, 2)
        self.assertGreater(f.corr_mom_cpi_fx, 0.5)


class CliTests(unittest.TestCase):
    def test_no_key_fails_without_output(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(cli.main(["--out", tmp]), 1)
            self.assertFalse(any(Path(tmp).iterdir()))

    def test_csv_run_updates_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "m.csv"
            evds.save(fake_levels(months=96), csv, SERIES)
            readme = Path(tmp) / "README.md"
            readme.write_text(f"x\n{START}\nold\n{END}\n")
            rc = cli.main(["--csv", str(csv), "--out", str(Path(tmp) / "r"),
                           "--update-readme", str(readme)])
            self.assertEqual(rc, 0)
            text = readme.read_text()
            self.assertIn("Key findings", text)
            self.assertIn("`TP.A`", text)
            for name in ["grafik1_trend.png", "grafik2_korelasyon.png", "grafik3_dashboard.png",
                         "annual.csv"]:
                self.assertTrue((Path(tmp) / "r" / name).exists(), name)

    def test_update_readme_requires_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "R.md"
            p.write_text("no markers")
            with self.assertRaises(ValueError):
                update_readme(p, "x")


if __name__ == "__main__":
    unittest.main()
