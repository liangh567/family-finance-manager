import sys
import unittest
from decimal import Decimal
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from ledger import InsufficientCash, InsufficientPosition, Position, apply_trade


class LedgerTest(unittest.TestCase):
    def test_buy_links_cash_and_uses_fee_in_average_cost(self):
        result = apply_trade(
            position=Position(quantity=Decimal("100"), total_cost=Decimal("1000")),
            cash_balance=Decimal("5000"),
            side="BUY",
            quantity=Decimal("50"),
            unit_price=Decimal("12"),
            fee=Decimal("5"),
        )

        self.assertEqual(Decimal("150"), result.position.quantity)
        self.assertEqual(Decimal("1605"), result.position.total_cost)
        self.assertEqual(Decimal("10.7"), result.position.average_cost)
        self.assertEqual(Decimal("4395"), result.cash_balance)
        self.assertEqual(Decimal("0"), result.realized_pnl)

    def test_sell_links_cash_and_realizes_profit(self):
        result = apply_trade(
            position=Position(quantity=Decimal("100"), total_cost=Decimal("1000")),
            cash_balance=Decimal("100"),
            side="SELL",
            quantity=Decimal("40"),
            unit_price=Decimal("15"),
            fee=Decimal("5"),
        )

        self.assertEqual(Decimal("60"), result.position.quantity)
        self.assertEqual(Decimal("600"), result.position.total_cost)
        self.assertEqual(Decimal("695"), result.cash_balance)
        self.assertEqual(Decimal("195"), result.realized_pnl)

    def test_buy_rejects_insufficient_cash(self):
        with self.assertRaises(InsufficientCash):
            apply_trade(
                Position(Decimal("0"), Decimal("0")),
                Decimal("100"),
                "BUY",
                Decimal("10"),
                Decimal("11"),
                Decimal("0"),
            )

    def test_sell_rejects_insufficient_position(self):
        with self.assertRaises(InsufficientPosition):
            apply_trade(
                Position(Decimal("5"), Decimal("50")),
                Decimal("0"),
                "SELL",
                Decimal("6"),
                Decimal("12"),
                Decimal("0"),
            )


if __name__ == "__main__":
    unittest.main()
