import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts")]
from listings import directory
from market import approved

class DataQuality(unittest.TestCase):
    def test_listing_requires_matching_exchange_and_issuer(self):
        data=("Nasdaq Traded|Symbol|Security Name|Listing Exchange|ETF|Test Issue\n"
              "Y|ANT|Anthropic, PBC - Class A Common Stock|Q|N|N\n"
              "Y|SPCX|Different Issuer|Q|N|N\n"
              "Y|KO|Coca-Cola Company (The) Common Stock|Q|N|N\n"
              "Y|SPY|State Street SPDR S&P 500 ETF Trust|P|Y|N\n"
              "File Creation Time: 1207202621:32|||||")
        listings=directory(lambda _:data.encode())
        self.assertEqual(listings["ANT"]["status"],"verified")
        self.assertEqual(listings["SPCX"]["status"],"mismatch")
        self.assertEqual(listings["KO"]["status"],"mismatch")
        self.assertEqual(listings["QQQ"]["status"],"missing")
        self.assertEqual(listings["SPY"]["exchange"],"NYSE Arca")
        self.assertEqual(listings["SPY"]["kind"],"ETF")
        with self.assertRaises(ValueError):
            directory(lambda _:data.rsplit("\n",1)[0].encode())

    def test_completed_bars_reject_intraday_weekends_and_invalid_volume(self):
        price=dict(day="2026-12-07",open=10,high=13,low=9,close=12,adjusted=12)
        def check(row,hour):
            return approved(lambda _:json.dumps({"KO":[row]}).encode(),
                "https://example.invalid/bars","https://example.invalid/license",["KO"],
                now=datetime(2026,12,7,hour,tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            check(price,20)
        with self.assertRaises(ValueError):
            check({**price,"day":"2026-12-06"},22)
        with self.assertRaises(ValueError):
            check({**price,"volume":-1},22)
        self.assertEqual(check(price,22)["KO"]["bars"][0][-1],None)
        self.assertEqual(check({**price,"volume":4500},22)["KO"]["bars"][0][-1],4500)
