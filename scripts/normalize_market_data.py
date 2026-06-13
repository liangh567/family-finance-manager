import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from market_data import normalize_quotes
from models import MarketQuote
from mx_adapter import extract_quote_rows


def _previous(raw: Dict[str, object]) -> Dict[str, MarketQuote]:
    result: Dict[str, MarketQuote] = {}
    for symbol, quote in raw.items():
        result[symbol] = MarketQuote(
            symbol=symbol,
            price=Decimal(str(quote["price"])),
            valuation_price=Decimal(str(quote["valuation_price"])),
            currency=quote["currency"],
            data_date=datetime.fromisoformat(quote["data_date"]).date(),
            fetched_at=datetime.fromisoformat(quote["fetched_at"]),
            source=quote["source"],
            quality=quote["quality"],
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize mx-finance-data quotes")
    parser.add_argument("--raw", required=True)
    parser.add_argument("--instruments", required=True)
    parser.add_argument("--previous")
    args = parser.parse_args()
    with open(args.raw, encoding="utf-8") as handle:
        raw = json.load(handle)
    with open(args.instruments, encoding="utf-8") as handle:
        instruments = json.load(handle)
    currencies = {item["symbol"]: item["currency"] for item in instruments}
    previous = {}
    if args.previous:
        with open(args.previous, encoding="utf-8") as handle:
            previous = _previous(json.load(handle))
    quotes = normalize_quotes(
        extract_quote_rows(raw, currencies),
        list(currencies),
        previous,
        datetime.now(timezone.utc),
    )
    print(
        json.dumps(
            [
                {
                    "symbol": quote.symbol,
                    "price": str(quote.price),
                    "valuation_price": str(quote.valuation_price),
                    "currency": quote.currency,
                    "data_date": quote.data_date.isoformat(),
                    "fetched_at": quote.fetched_at.isoformat(),
                    "source": quote.source,
                    "quality": quote.quality,
                }
                for quote in quotes
            ],
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
