import json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from market import approved
from update import ISSUERS
class Publication(unittest.TestCase):
    def test_snapshot(self):
        s=json.loads((ROOT/'dist/data/snapshot.json').read_text())
        self.assertEqual([x['symbol'] for x in s['stocks']],list(ISSUERS))
        for x in s['stocks']:
            self.assertTrue(all(f['url'].startswith('https://www.sec.gov/Archives/') for f in x['filings']))
        self.assertTrue(all(n['url'].startswith('https://www.federalreserve.gov/') for n in s['news']))
        self.assertEqual(len({r['date'] for r in s['reports']}),len(s['reports']))
    def test_only_public_assets(self):
        files={str(p.relative_to(ROOT/'dist')) for p in (ROOT/'dist').rglob('*') if p.is_file()}
        self.assertEqual(files,{'index.html','site.css','site.js','data/snapshot.json'})
    def test_unlicensed_feed_rejected(self):
        with self.assertRaises(ValueError):approved(None,'https://example.invalid/prices','',ISSUERS)
    def test_invalid_prices_rejected(self):
        body=b'{"KO":[{"day":"2025-01-02","open":12,"high":10,"low":9,"close":11,"adjusted":11}]}'
        with self.assertRaises(ValueError):approved(lambda _:body,'https://example.invalid/prices','https://example.invalid/license',ISSUERS)
