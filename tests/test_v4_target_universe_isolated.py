"""V4 issuer-universe contract, independent of the legacy company feed."""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED = {"600019", "000898", "000932", "600010", "600022", "000709", "000825", "600282", "600808", "601003"}


class V4TargetUniverseTests(unittest.TestCase):
    def test_exact_issuer_universe_and_unique_identifiers(self):
        companies = json.loads((ROOT / "config/v4_target_companies.json").read_text(encoding="utf-8"))
        self.assertEqual(len(companies), 10)
        self.assertEqual({c["ticker"] for c in companies}, EXPECTED)
        self.assertEqual(len({c["id"] for c in companies}), 10)
        self.assertEqual(len({c["yahoo_ticker"] for c in companies}), 10)

    def test_exchange_currency_and_required_fields(self):
        companies = json.loads((ROOT / "config/v4_target_companies.json").read_text(encoding="utf-8"))
        for company in companies:
            with self.subTest(ticker=company["ticker"]):
                for key in ("id", "name", "name_cn", "ticker", "yahoo_ticker", "market", "exchange"):
                    self.assertTrue(isinstance(company[key], str) and company[key].strip(), key)
                suffix = ".SS" if company["exchange"] == "SSE" else ".SZ"
                self.assertIn(company["exchange"], ("SSE", "SZSE"))
                self.assertEqual(company["market"], company["exchange"])
                self.assertEqual(company["yahoo_ticker"], company["ticker"] + suffix)
                self.assertEqual(company["report_currency"], "CNY")
                self.assertEqual(company["trade_currency"], "CNY")

    def test_legacy_company_feed_is_not_overwritten(self):
        self.assertTrue((ROOT / "data/companies.json").is_file())


if __name__ == "__main__":
    unittest.main()
