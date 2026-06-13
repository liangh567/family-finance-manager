from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Dict, Iterable, List, Mapping, Sequence

from models import MarketQuote


class MarketDataError(ValueError):
    pass


def chunk_symbols(symbols: Sequence[str], size: int = 5) -> List[List[str]]:
    if size <= 0:
        raise ValueError("Batch size must be positive")
    return [list(symbols[index : index + size]) for index in range(0, len(symbols), size)]


def _value(row: Mapping[str, object], names: Iterable[str]) -> object:
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return value
    return None


def _parse_row(row: Mapping[str, object], fetched_at: datetime) -> MarketQuote:
    symbol = str(_value(row, ("symbol", "code", "证券代码", "基金代码")) or "").strip()
    currency = str(_value(row, ("currency", "币种")) or "").strip().upper()
    raw_price = _value(row, ("price", "close", "nav", "最新价", "收盘价", "单位净值"))
    raw_date = _value(row, ("data_date", "date", "交易日期", "净值日期"))
    if not symbol or not currency or raw_price is None or raw_date is None:
        raise MarketDataError("Structured quote row lacks symbol, price, currency, or date")
    try:
        price = Decimal(str(raw_price))
        data_date = datetime.fromisoformat(str(raw_date)).date()
    except (InvalidOperation, ValueError) as exc:
        raise MarketDataError("Structured quote row contains invalid price or date") from exc
    if price <= 0:
        raise MarketDataError("Quote price must be positive")
    return MarketQuote(
        symbol=symbol,
        price=price,
        valuation_price=price,
        currency=currency,
        data_date=data_date,
        fetched_at=fetched_at,
        source="mx-finance-data",
        quality="VALID",
    )


def normalize_quotes(
    rows: Iterable[Mapping[str, object]],
    requested_symbols: Sequence[str],
    previous_quotes: Dict[str, MarketQuote],
    fetched_at: datetime,
    anomaly_threshold: Decimal = Decimal("0.30"),
) -> List[MarketQuote]:
    parsed: Dict[str, MarketQuote] = {}
    for row in rows:
        quote = _parse_row(row, fetched_at)
        parsed[quote.symbol] = quote

    normalized: List[MarketQuote] = []
    missing_without_fallback: List[str] = []
    for symbol in requested_symbols:
        current = parsed.get(symbol)
        previous = previous_quotes.get(symbol)
        if current is None:
            if previous is None:
                missing_without_fallback.append(symbol)
                continue
            normalized.append(
                MarketQuote(
                    symbol=previous.symbol,
                    price=previous.price,
                    valuation_price=previous.valuation_price,
                    currency=previous.currency,
                    data_date=previous.data_date,
                    fetched_at=fetched_at,
                    source=previous.source,
                    quality="STALE",
                )
            )
            continue

        if previous is not None:
            move = abs(current.price / previous.valuation_price - Decimal("1"))
            if move > anomaly_threshold:
                current = MarketQuote(
                    symbol=current.symbol,
                    price=current.price,
                    valuation_price=previous.valuation_price,
                    currency=current.currency,
                    data_date=current.data_date,
                    fetched_at=current.fetched_at,
                    source=current.source,
                    quality="PENDING_REVIEW",
                )
        normalized.append(current)

    if missing_without_fallback:
        raise MarketDataError(
            "No current or previous quote for: " + ", ".join(missing_without_fallback)
        )
    return normalized
