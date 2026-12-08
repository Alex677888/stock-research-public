import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from email.message import Message

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import update
from macro import SERIES, observations
from market import forecast_log

class StageSix(unittest.TestCase):
    def test_official_macro_labels_and_missing_values(self):
        fields = ",".join(SERIES)
        rows = ",".join(["3"] * len(SERIES))
        empty = "," * (len(SERIES) - 1)
        payload=f"observation_date,{fields}\n2026-01-02,{rows}\n2026-01-05,{empty}\n"
        result=observations(lambda _:payload.encode())
        self.assertEqual(set(result),set(SERIES))
        self.assertEqual(result["VIXCLS"]["period"],"2026-01-02")
        self.assertIn("Cboe",result["VIXCLS"]["source"])

    def test_transient_failure_retries(self):
        with patch("update.urlopen", side_effect=URLError("test")) as fetch, patch("update.time.sleep"):
            with self.assertRaises(URLError):
                update.get("https://test.invalid/")
            self.assertEqual(fetch.call_count,3)

    def test_rate_limit_not_retried_immediately(self):
        error=HTTPError("https://test.invalid/",429,"limited",Message(),None)
        with patch("update.urlopen", side_effect=error) as fetch:
            with self.assertRaises(HTTPError):
                update.get("https://test.invalid/")
            self.assertEqual(fetch.call_count,1)

    def test_forecasts_are_frozen_then_compared(self):
        bars=[]
        start=date(2026,1,5)
        for i in range(28):
            day=(start+timedelta(days=i)).isoformat()
            bars.append([day,100+i,101+i,99+i,100+i,100+i])
        quote={"source":"test","license":"test","bars":bars[:25]}
        now=f"{bars[24][0]}T21:15:00+00:00"
        generated=forecast_log({},{"TEST":quote},now)
        self.assertEqual(len(generated["TEST"]),3)
        self.assertEqual(set(r["signal"] for r in generated["TEST"].values()),{"上涨"})
        checked=forecast_log(generated,{"TEST":{**quote,"bars":bars}},f"{bars[-1][0]}T21:15:00+00:00")
        row=checked["TEST"][bars[24][0]+":1"]
        self.assertEqual(row["issued"],now)
        self.assertEqual(row["outcome"],"上涨")
        self.assertGreater(row["actual"],0)
        self.assertEqual(forecast_log(checked,{},now),{})
