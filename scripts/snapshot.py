from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, Mapping

from models import DailySnapshot


ATTRIBUTION_KEYS = ("market", "fx", "income", "external_flow", "liability")


def _decimal(value: object) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _fx(currency: str, fx_to_cny: Mapping[str, object]) -> Decimal:
    try:
        rate = _decimal(fx_to_cny[currency])
    except KeyError as exc:
        raise ValueError(f"Missing CNY FX rate for {currency}") from exc
    if rate <= 0:
        raise ValueError(f"FX rate for {currency} must be positive")
    return rate


def build_snapshot(
    valuation_date: date,
    cash_accounts: Iterable[Mapping[str, object]],
    holdings: Iterable[Mapping[str, object]],
    liabilities: Iterable[Mapping[str, object]],
    fx_to_cny: Mapping[str, object],
    previous_net_worth: Decimal,
    attribution: Mapping[str, object],
) -> DailySnapshot:
    category_totals: Dict[str, Decimal] = {}
    quality_warnings = []

    for account in cash_accounts:
        value = _decimal(account["balance"]) * _fx(str(account["currency"]), fx_to_cny)
        category_totals["CASH"] = category_totals.get("CASH", Decimal("0")) + value

    for holding in holdings:
        value = (
            _decimal(holding["quantity"])
            * _decimal(holding["price"])
            * _fx(str(holding["currency"]), fx_to_cny)
        )
        asset_class = str(holding["asset_class"])
        category_totals[asset_class] = category_totals.get(
            asset_class, Decimal("0")
        ) + value
        quality = str(holding.get("quality", "VALID"))
        if quality != "VALID":
            quality_warnings.append(f"{holding['symbol']}: {quality}")

    total_assets = sum(category_totals.values(), Decimal("0"))
    total_liabilities = sum(
        (
            _decimal(item["balance"]) * _fx(str(item["currency"]), fx_to_cny)
            for item in liabilities
        ),
        Decimal("0"),
    )
    net_worth = total_assets - total_liabilities
    change = net_worth - previous_net_worth
    components = {
        key: _decimal(attribution.get(key, "0")) for key in ATTRIBUTION_KEYS
    }
    components["unexplained"] = change - sum(components.values(), Decimal("0"))

    return DailySnapshot(
        valuation_date=valuation_date,
        total_assets=total_assets,
        total_liabilities=total_liabilities,
        net_worth=net_worth,
        change=change,
        attribution=components,
        category_totals=category_totals,
        quality_warnings=quality_warnings,
    )
