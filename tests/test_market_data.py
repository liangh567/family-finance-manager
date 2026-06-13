import sys
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from market_data import MarketDataError, chunk_symbols, normalize_quotes
from models import MarketQuote


class MarketDataTest(unittest.TestCase):
    def test_symbols_are_batched_five_at_a_time(self):
        symbols = [f"S{i}" for i in range(12)]
        self.assertEqual(
            [symbols[:5], symbols[5:10], symbols[10:]],
            chunk_symbols(symbols),
        )

    def test_structured_rows_are_normalized(self):
        quotes = normalize_quotes(
            rows=[
                {
                    "symbol": "AAPL",
                    "price": "200.50",
                    "currency": "USD",
                    "data_date": "2026-06-12",
                }
            ],
            requested_symbols=["AAPL"],
            previous_quotes={},
            fetched_at=datetime(2026, 6, 13, 7, tzinfo=timezone.utc),
        )

        self.assertEqual(Decimal("200.50"), quotes[0].price)
        self.assertEqual(Decimal("200.50"), quotes[0].valuation_price)
        self.assertEqual("VALID", quotes[0].quality)

    def test_missing_quote_uses_previous_and_is_stale(self):
        previous = MarketQuote(
            symbol="0700.HK",
            price=Decimal("410"),
            valuation_price=Decimal("410"),
            currency="HKD",
            data_date=date(2026, 6, 11),
            fetched_at=datetime(2026, 6, 12, tzinfo=timezone.utc),
            source="mx-finance-data",
            quality="VALID",
        )

        quotes = normalize_quotes(
            rows=[],
            requested_symbols=["0700.HK"],
            previous_quotes={"0700.HK": previous},
            fetched_at=datetime(2026, 6, 13, tzinfo=timezone.utc),
        )

        self.assertEqual("STALE", quotes[0].quality)
        self.assertEqual(Decimal("410"), quotes[0].valuation_price)

    def test_large_jump_is_quarantined_for_review(self):
        previous = MarketQuote(
            symbol="600519.SH",
            price=Decimal("1500"),
            valuation_price=Decimal("1500"),
            currency="CNY",
            data_date=date(2026, 6, 11),
            fetched_at=datetime(2026, 6, 12, tzinfo=timezone.utc),
            source="mx-finance-data",
            quality="VALID",
        )

        quotes = normalize_quotes(
            rows=[
                {
                    "symbol": "600519.SH",
                    "price": "2100",
                    "currency": "CNY",
                    "data_date": "2026-06-12",
                }
            ],
            requested_symbols=["600519.SH"],
            previous_quotes={"600519.SH": previous},
            fetched_at=datetime(2026, 6, 13, tzinfo=timezone.utc),
        )

        self.assertEqual("PENDING_REVIEW", quotes[0].quality)
        self.assertEqual(Decimal("1500"), quotes[0].valuation_price)
        self.assertEqual(Decimal("2100"), quotes[0].price)

    def test_total_failure_without_previous_quotes_is_explicit(self):
        with self.assertRaises(MarketDataError):
            normalize_quotes(
                rows=[],
                requested_symbols=["UNKNOWN"],
                previous_quotes={},
                fetched_at=datetime(2026, 6, 13, tzinfo=timezone.utc),
            )


if __name__ == "__main__":
    unittest.main()
