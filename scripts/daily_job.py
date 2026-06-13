import argparse
import json
from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, List, Mapping

from market_data import chunk_symbols
from models import DailySnapshot
from report import render_daily_report
from snapshot import build_snapshot


def prepare_market_queries(
    instruments: Iterable[Mapping[str, object]],
) -> List[Dict[str, object]]:
    items = list(instruments)
    by_symbol = {str(item["symbol"]): item for item in items}
    requests: List[Dict[str, object]] = []
    for symbols in chunk_symbols(list(by_symbol), 5):
        names = [str(by_symbol[symbol].get("query_name") or symbol) for symbol in symbols]
        requests.append(
            {
                "symbols": symbols,
                "currencies": {
                    symbol: str(by_symbol[symbol]["currency"]) for symbol in symbols
                },
                "query": (
                    "查询以下标的最近一个可用交易日的证券代码、最新价或单位净值、"
                    f"币种和交易日期：{', '.join(names)}。必须返回结构化数据。"
                ),
            }
        )
    return requests


def build_daily_snapshot(payload: Mapping[str, object]) -> DailySnapshot:
    required = (
        "valuation_date",
        "cash_accounts",
        "holdings",
        "liabilities",
        "fx_to_cny",
        "previous_net_worth",
        "attribution",
    )
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError("Missing daily valuation fields: " + ", ".join(missing))
    return build_snapshot(
        valuation_date=date.fromisoformat(str(payload["valuation_date"])),
        cash_accounts=payload["cash_accounts"],
        holdings=payload["holdings"],
        liabilities=payload["liabilities"],
        fx_to_cny=payload["fx_to_cny"],
        previous_net_worth=Decimal(str(payload["previous_net_worth"])),
        attribution=payload["attribution"],
    )


def snapshot_to_dict(snapshot: DailySnapshot) -> Dict[str, object]:
    return {
        "valuation_date": snapshot.valuation_date.isoformat(),
        "total_assets": str(snapshot.total_assets),
        "total_liabilities": str(snapshot.total_liabilities),
        "net_worth": str(snapshot.net_worth),
        "change": str(snapshot.change),
        "attribution": {
            key: str(value) for key, value in snapshot.attribution.items()
        },
        "category_totals": {
            key: str(value) for key, value in snapshot.category_totals.items()
        },
        "quality_warnings": snapshot.quality_warnings,
    }


def _load(path: str) -> object:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    parser = argparse.ArgumentParser(description="Family finance daily workflow")
    subparsers = parser.add_subparsers(dest="command", required=True)
    prepare = subparsers.add_parser("prepare-queries")
    prepare.add_argument("--input", required=True, help="Instrument JSON array")
    report = subparsers.add_parser("build-report")
    report.add_argument("--input", required=True, help="Daily valuation JSON")
    args = parser.parse_args()

    if args.command == "prepare-queries":
        print(
            json.dumps(
                prepare_market_queries(_load(args.input)),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    snapshot = build_daily_snapshot(_load(args.input))
    print(
        json.dumps(
            {"snapshot": snapshot_to_dict(snapshot), "report": render_daily_report(snapshot)},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
