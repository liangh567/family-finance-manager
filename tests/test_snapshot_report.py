import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from report import render_daily_report
from snapshot import build_snapshot


class SnapshotReportTest(unittest.TestCase):
    def test_snapshot_values_in_cny_and_reconciles_change(self):
        snapshot = build_snapshot(
            valuation_date=date(2026, 6, 13),
            cash_accounts=[
                {"name": "CNY Cash", "balance": "10000", "currency": "CNY"},
                {"name": "USD Cash", "balance": "1000", "currency": "USD"},
            ],
            holdings=[
                {
                    "symbol": "AAPL",
                    "asset_class": "US_STOCK",
                    "quantity": "10",
                    "price": "200",
                    "currency": "USD",
                    "quality": "VALID",
                }
            ],
            liabilities=[
                {"name": "Mortgage", "balance": "50000", "currency": "CNY"}
            ],
            fx_to_cny={"CNY": "1", "USD": "7.2"},
            previous_net_worth=Decimal("-20000"),
            attribution={
                "market": "1000",
                "fx": "200",
                "income": "100",
                "external_flow": "300",
                "liability": "-100",
            },
        )

        self.assertEqual(Decimal("31600.0"), snapshot.total_assets)
        self.assertEqual(Decimal("50000"), snapshot.total_liabilities)
        self.assertEqual(Decimal("-18400.0"), snapshot.net_worth)
        self.assertEqual(Decimal("100"), snapshot.attribution["unexplained"])
        self.assertEqual(snapshot.change, sum(snapshot.attribution.values()))

    def test_report_includes_quality_warning_and_change_components(self):
        snapshot = build_snapshot(
            valuation_date=date(2026, 6, 13),
            cash_accounts=[{"name": "Cash", "balance": "1000", "currency": "CNY"}],
            holdings=[
                {
                    "symbol": "0700.HK",
                    "asset_class": "HK_STOCK",
                    "quantity": "10",
                    "price": "400",
                    "currency": "HKD",
                    "quality": "STALE",
                }
            ],
            liabilities=[],
            fx_to_cny={"CNY": "1", "HKD": "0.92"},
            previous_net_worth=Decimal("4500"),
            attribution={"market": "100", "fx": "50"},
        )

        report = render_daily_report(snapshot)

        self.assertIn("家庭净资产日报", report)
        self.assertIn("市场价格影响", report)
        self.assertIn("汇率影响", report)
        self.assertIn("0700.HK", report)
        self.assertIn("STALE", report)


if __name__ == "__main__":
    unittest.main()
