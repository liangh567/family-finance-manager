import argparse
import json
from decimal import Decimal

from ledger import Position, apply_trade


def main() -> int:
    parser = argparse.ArgumentParser(description="Calculate a linked-cash trade")
    parser.add_argument("--side", choices=("BUY", "SELL"), required=True)
    parser.add_argument("--position-quantity", required=True)
    parser.add_argument("--position-cost", required=True)
    parser.add_argument("--cash-balance", required=True)
    parser.add_argument("--quantity", required=True)
    parser.add_argument("--unit-price", required=True)
    parser.add_argument("--fee", default="0")
    args = parser.parse_args()
    result = apply_trade(
        Position(Decimal(args.position_quantity), Decimal(args.position_cost)),
        Decimal(args.cash_balance),
        args.side,
        Decimal(args.quantity),
        Decimal(args.unit_price),
        Decimal(args.fee),
    )
    print(
        json.dumps(
            {
                "quantity": str(result.position.quantity),
                "total_cost": str(result.position.total_cost),
                "average_cost": str(result.position.average_cost),
                "cash_balance": str(result.cash_balance),
                "realized_pnl": str(result.realized_pnl),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
