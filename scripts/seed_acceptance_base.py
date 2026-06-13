import argparse
import json
from datetime import date
from decimal import Decimal
from typing import Dict, List, Mapping, Sequence

from bootstrap_base import _run
from snapshot import build_snapshot


MEMBER_NAME = "验收家庭共同"

ACCOUNTS = [
    {"name": "验收人民币银行", "type": "银行", "currency": "CNY", "balance": 100000},
    {"name": "验收港股券商", "type": "券商", "currency": "HKD", "balance": 20000},
    {"name": "验收美股券商", "type": "券商", "currency": "USD", "balance": 5000},
]

INSTRUMENTS = [
    {"name": "验收债券基金", "symbol": "TEST-BOND", "asset_class": "债券基金", "market": "FUND", "currency": "CNY"},
    {"name": "验收股票基金", "symbol": "TEST-EQUITY", "asset_class": "股票基金", "market": "FUND", "currency": "CNY"},
    {"name": "验收A股", "symbol": "600000.SH", "asset_class": "A股", "market": "CN", "currency": "CNY"},
    {"name": "验收港股", "symbol": "0700.HK", "asset_class": "港股", "market": "HK", "currency": "HKD"},
    {"name": "验收美股", "symbol": "AAPL", "asset_class": "美股", "market": "US", "currency": "USD"},
]

POSITIONS = [
    {"account": "验收人民币银行", "symbol": "TEST-BOND", "quantity": Decimal("10000"), "cost": Decimal("10000")},
    {"account": "验收人民币银行", "symbol": "TEST-EQUITY", "quantity": Decimal("5000"), "cost": Decimal("8500")},
    {"account": "验收人民币银行", "symbol": "600000.SH", "quantity": Decimal("1000"), "cost": Decimal("9800")},
    {"account": "验收港股券商", "symbol": "0700.HK", "quantity": Decimal("200"), "cost": Decimal("76000")},
    {"account": "验收美股券商", "symbol": "AAPL", "quantity": Decimal("20"), "cost": Decimal("3600")},
]

DAY_QUOTES = [
    {
        "date": "2026-06-11",
        "fx": {"CNY": Decimal("1"), "HKD": Decimal("0.91"), "USD": Decimal("7.18")},
        "prices": {
            "TEST-BOND": ("1.050", "VALID", "1.050"),
            "TEST-EQUITY": ("1.800", "VALID", "1.800"),
            "600000.SH": ("10.00", "VALID", "10.00"),
            "0700.HK": ("400.00", "VALID", "400.00"),
            "AAPL": ("200.00", "VALID", "200.00"),
        },
    },
    {
        "date": "2026-06-12",
        "fx": {"CNY": Decimal("1"), "HKD": Decimal("0.92"), "USD": Decimal("7.20")},
        "prices": {
            "TEST-BOND": ("1.051", "VALID", "1.051"),
            "TEST-EQUITY": ("1.820", "VALID", "1.820"),
            "600000.SH": ("10.20", "VALID", "10.20"),
            "0700.HK": ("400.00", "STALE", "400.00"),
            "AAPL": ("202.00", "VALID", "202.00"),
        },
    },
    {
        "date": "2026-06-13",
        "fx": {"CNY": Decimal("1"), "HKD": Decimal("0.93"), "USD": Decimal("7.22")},
        "prices": {
            "TEST-BOND": ("1.052", "VALID", "1.052"),
            "TEST-EQUITY": ("1.790", "VALID", "1.790"),
            "600000.SH": ("15.00", "PENDING_REVIEW", "10.20"),
            "0700.HK": ("405.00", "VALID", "405.00"),
            "AAPL": ("198.00", "VALID", "198.00"),
        },
    },
]


def _holding_rows(prices: Mapping[str, Sequence[str]]) -> List[Dict[str, object]]:
    instrument_by_symbol = {item["symbol"]: item for item in INSTRUMENTS}
    rows = []
    for position in POSITIONS:
        instrument = instrument_by_symbol[position["symbol"]]
        original, quality, valuation = prices[position["symbol"]]
        rows.append(
            {
                "symbol": position["symbol"],
                "asset_class": instrument["asset_class"],
                "quantity": position["quantity"],
                "price": Decimal(valuation),
                "currency": instrument["currency"],
                "quality": quality,
                "original_price": Decimal(original),
            }
        )
    return rows


def _market_and_fx_attribution(
    previous: Mapping[str, object],
    current: Mapping[str, object],
) -> Dict[str, Decimal]:
    previous_fx = previous["fx"]
    current_fx = current["fx"]
    market = Decimal("0")
    fx = Decimal("0")
    positions = {item["symbol"]: item for item in POSITIONS}
    instruments = {item["symbol"]: item for item in INSTRUMENTS}
    for symbol, position in positions.items():
        currency = instruments[symbol]["currency"]
        previous_price = Decimal(previous["prices"][symbol][2])
        current_price = Decimal(current["prices"][symbol][2])
        quantity = position["quantity"]
        market += quantity * (current_price - previous_price) * previous_fx[currency]
        fx += quantity * current_price * (current_fx[currency] - previous_fx[currency])
    for account in ACCOUNTS:
        currency = account["currency"]
        fx += Decimal(str(account["balance"])) * (
            current_fx[currency] - previous_fx[currency]
        )
    return {
        "market": market,
        "fx": fx,
        "income": Decimal("0"),
        "external_flow": Decimal("0"),
        "liability": Decimal("0"),
    }


def build_acceptance_days() -> List[Dict[str, object]]:
    cash_accounts = [
        {"name": item["name"], "balance": item["balance"], "currency": item["currency"]}
        for item in ACCOUNTS
    ]
    liabilities = [{"name": "验收房贷", "balance": 500000, "currency": "CNY"}]
    days: List[Dict[str, object]] = []
    previous_net_worth = Decimal("0")
    for index, source in enumerate(DAY_QUOTES):
        holdings = _holding_rows(source["prices"])
        attribution = (
            {"market": 0, "fx": 0, "income": 0, "external_flow": 0, "liability": 0}
            if index == 0
            else _market_and_fx_attribution(DAY_QUOTES[index - 1], source)
        )
        snapshot = build_snapshot(
            valuation_date=date.fromisoformat(source["date"]),
            cash_accounts=cash_accounts,
            holdings=holdings,
            liabilities=liabilities,
            fx_to_cny=source["fx"],
            previous_net_worth=previous_net_worth,
            attribution=attribution,
        )
        if index == 0:
            snapshot = build_snapshot(
                valuation_date=snapshot.valuation_date,
                cash_accounts=cash_accounts,
                holdings=holdings,
                liabilities=liabilities,
                fx_to_cny=source["fx"],
                previous_net_worth=snapshot.net_worth,
                attribution=attribution,
            )
        if snapshot.attribution["unexplained"] != 0:
            raise ValueError(f"Acceptance day {source['date']} does not reconcile")
        quotes = [
            {
                "symbol": symbol,
                "original_price": Decimal(values[0]),
                "quality": values[1],
                "valuation_price": Decimal(values[2]),
                "currency": next(
                    item["currency"] for item in INSTRUMENTS if item["symbol"] == symbol
                ),
                "date": source["date"],
            }
            for symbol, values in source["prices"].items()
        ]
        days.append({"snapshot": snapshot, "quotes": quotes})
        previous_net_worth = snapshot.net_worth
    return days


def _record_ids(result: Mapping[str, object]) -> List[str]:
    data = result.get("data")
    if isinstance(data, Mapping):
        ids = data.get("record_id_list")
        if isinstance(ids, list):
            return [str(item) for item in ids]
    raise RuntimeError("Record creation result did not include record IDs")


def _batch_create(
    base_token: str,
    identity: str,
    table: str,
    fields: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> List[str]:
    result = _run(
        [
            "lark-cli",
            "base",
            "+record-batch-create",
            "--as",
            identity,
            "--base-token",
            base_token,
            "--table-id",
            table,
            "--json",
            json.dumps({"fields": fields, "rows": rows}, ensure_ascii=False),
        ]
    )
    return _record_ids(result)


def seed(base_token: str, identity: str) -> Dict[str, int]:
    member_id = _batch_create(
        base_token,
        identity,
        "家庭成员",
        ["成员名称", "角色", "归属类型", "启用"],
        [[MEMBER_NAME, "admin", "家庭共同", True]],
    )[0]
    member_link = [{"id": member_id}]

    account_ids = _batch_create(
        base_token,
        identity,
        "账户",
        ["账户名称", "账户类型", "归属成员", "币种", "现金余额", "结算账户", "启用", "余额日期"],
        [
            [
                item["name"],
                item["type"],
                member_link,
                item["currency"],
                item["balance"],
                True,
                True,
                "2026-06-13 00:00:00",
            ]
            for item in ACCOUNTS
        ],
    )
    account_by_name = dict(zip((item["name"] for item in ACCOUNTS), account_ids))

    instrument_ids = _batch_create(
        base_token,
        identity,
        "金融标的",
        ["标的名称", "标准代码", "资产类别", "市场", "币种", "妙想查询标识", "启用"],
        [
            [
                item["name"],
                item["symbol"],
                item["asset_class"],
                item["market"],
                item["currency"],
                item["symbol"],
                True,
            ]
            for item in INSTRUMENTS
        ],
    )
    instrument_by_symbol = dict(
        zip((item["symbol"] for item in INSTRUMENTS), instrument_ids)
    )

    _batch_create(
        base_token,
        identity,
        "持仓",
        ["持仓键", "账户", "归属成员", "金融标的", "数量", "总成本", "平均成本", "已实现盈亏", "更新时间", "启用"],
        [
            [
                f"ACCEPT-{item['account']}-{item['symbol']}",
                [{"id": account_by_name[item["account"]]}],
                member_link,
                [{"id": instrument_by_symbol[item["symbol"]]}],
                float(item["quantity"]),
                float(item["cost"]),
                float(item["cost"] / item["quantity"]),
                0,
                "2026-06-13 07:00:00",
                True,
            ]
            for item in POSITIONS
        ],
    )
    _batch_create(
        base_token,
        identity,
        "负债",
        ["负债名称", "负债类型", "归属成员", "币种", "当前余额", "余额日期", "启用", "备注"],
        [["验收房贷", "房贷", member_link, "CNY", 500000, "2026-06-13 00:00:00", True, "合成验收数据"]],
    )

    days = build_acceptance_days()
    quote_rows = []
    snapshot_rows = []
    for day in days:
        snapshot = day["snapshot"]
        for quote in day["quotes"]:
            quote_rows.append(
                [
                    f"ACCEPT-{quote['symbol']}-{quote['date']}",
                    [{"id": instrument_by_symbol[quote["symbol"]]}],
                    float(quote["original_price"]),
                    float(quote["valuation_price"]),
                    quote["currency"],
                    f"{quote['date']} 00:00:00",
                    f"{quote['date']} 07:00:00",
                    "acceptance-fixture",
                    quote["quality"],
                ]
            )
        snapshot_rows.append(
            [
                f"ACCEPT-{snapshot.valuation_date.isoformat()}",
                f"{snapshot.valuation_date.isoformat()} 00:00:00",
                float(snapshot.total_assets),
                float(snapshot.total_liabilities),
                float(snapshot.net_worth),
                float(snapshot.change),
                float(snapshot.attribution["market"]),
                float(snapshot.attribution["fx"]),
                float(snapshot.attribution["income"]),
                float(snapshot.attribution["external_flow"]),
                float(snapshot.attribution["liability"]),
                float(snapshot.attribution["unexplained"]),
                json.dumps(
                    {key: str(value) for key, value in snapshot.category_totals.items()},
                    ensure_ascii=False,
                ),
                json.dumps(snapshot.quality_warnings, ensure_ascii=False),
                "OFFICIAL",
                1,
            ]
        )
    _batch_create(
        base_token,
        identity,
        "行情快照",
        ["行情键", "金融标的", "原始价格", "估值价格", "币种", "数据日期", "抓取时间", "数据来源", "质量状态"],
        quote_rows,
    )
    _batch_create(
        base_token,
        identity,
        "家庭每日快照",
        ["快照键", "估值日期", "总资产", "总负债", "净资产", "净资产变化", "市场价格影响", "汇率影响", "利息分红", "外部净流入", "负债变化", "未解释差额", "分类汇总JSON", "数据质量JSON", "快照状态", "版本"],
        snapshot_rows,
    )
    _batch_create(
        base_token,
        identity,
        "操作日志",
        ["操作编号", "动作", "操作者OpenID", "生效日期", "状态", "预览摘要", "请求JSON", "已完成步骤JSON", "结果JSON", "更新时间"],
        [
            [
                "FM-20260613-9001",
                "每日估值",
                "acceptance-fixture",
                "2026-06-13 00:00:00",
                "COMPLETED",
                "三个模拟估值日验收",
                "{}",
                json.dumps(["行情快照", "家庭每日快照"], ensure_ascii=False),
                json.dumps({"days": 3, "reconciled": True}, ensure_ascii=False),
                "2026-06-13 07:00:00",
            ]
        ],
    )
    return {
        "members": 1,
        "accounts": len(ACCOUNTS),
        "instruments": len(INSTRUMENTS),
        "holdings": len(POSITIONS),
        "liabilities": 1,
        "quotes": len(quote_rows),
        "snapshots": len(snapshot_rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed the family finance acceptance Base")
    parser.add_argument("--base-token", required=True)
    parser.add_argument("--identity", choices=("user", "bot"), default="user")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    days = build_acceptance_days()
    if not args.execute:
        print(
            json.dumps(
                {
                    "days": [day["snapshot"].valuation_date.isoformat() for day in days],
                    "all_reconciled": all(
                        day["snapshot"].attribution["unexplained"] == 0 for day in days
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(json.dumps(seed(args.base_token, args.identity), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
