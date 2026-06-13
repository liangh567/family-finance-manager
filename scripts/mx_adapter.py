import re
from datetime import datetime
from typing import Dict, Iterable, List, Mapping

from market_data import MarketDataError


PRICE_LABELS = ("最新价", "收盘价", "单位净值", "复权收盘价")
DATE_LABELS = ("交易日期", "净值日期", "数据日期", "日期")
SYMBOL_IN_LABEL = re.compile(r"\(([^()]+)\)\s*$")


def _dto_list(raw: Mapping[str, object]) -> List[Mapping[str, object]]:
    code = raw.get("code")
    status = raw.get("status")
    if code not in (None, 0, 200, "0", "200") or status not in (
        None,
        0,
        200,
        "0",
        "200",
    ):
        raise MarketDataError("mx-finance-data returned a business error")
    data = raw.get("data")
    if not isinstance(data, Mapping):
        raise MarketDataError("mx-finance-data response lacks data")
    result = data.get("searchDataResultDTO")
    if not isinstance(result, Mapping):
        raise MarketDataError("mx-finance-data response lacks search result")
    dto_list = result.get("dataTableDTOList")
    if not isinstance(dto_list, list):
        raise MarketDataError("mx-finance-data response lacks data tables")
    return [item for item in dto_list if isinstance(item, Mapping)]


def _first(values: object) -> str:
    if isinstance(values, list):
        return str(values[0]).strip() if values else ""
    return str(values).strip() if values is not None else ""


def _indicator(
    table: Mapping[str, object],
    name_map: Mapping[str, object],
    accepted_labels: Iterable[str],
) -> str:
    for key, label in name_map.items():
        label_text = str(label)
        if any(accepted in label_text for accepted in accepted_labels):
            value = _first(table.get(key))
            if value and value != "-":
                return value
    return ""


def _normalize_date(value: str) -> str:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    raise MarketDataError(f"Unsupported market-data date: {value}")


def _canonical_symbol(symbol: str) -> str:
    text = symbol.strip().upper()
    if "." not in text:
        return text
    code, market = text.rsplit(".", 1)
    if market == "HK":
        return f"{code.lstrip('0') or '0'}.HK"
    if market in {"O", "N", "US"}:
        return code
    return text


def _requested_symbol(
    source_symbol: str,
    instrument_currencies: Mapping[str, str],
) -> str:
    canonical = _canonical_symbol(source_symbol)
    for requested in instrument_currencies:
        if _canonical_symbol(requested) == canonical:
            return requested
    return ""


def _matrix_quote_rows(
    dto: Mapping[str, object],
    table: Mapping[str, object],
    instrument_currencies: Dict[str, str],
) -> List[Dict[str, str]]:
    labels = [str(dto.get("entityName") or "")]
    name_map = dto.get("nameMap")
    if isinstance(name_map, Mapping):
        labels.extend(str(label) for label in name_map.values())
    if not any(
        accepted in label for accepted in PRICE_LABELS for label in labels
    ):
        return []

    entity_values = [
        (str(label), values)
        for label, values in table.items()
        if not str(label).startswith("headName")
        and SYMBOL_IN_LABEL.search(str(label)) is not None
    ]
    if not entity_values:
        return []

    data_date = _first(table.get("headName"))
    if not data_date:
        return []
    normalized_date = _normalize_date(data_date)
    rows: List[Dict[str, str]] = []
    for label, values in entity_values:
        match = SYMBOL_IN_LABEL.search(label)
        if match is None:
            continue
        requested = _requested_symbol(match.group(1), instrument_currencies)
        price = _first(values)
        if not requested or not price or price == "-":
            continue
        rows.append(
            {
                "symbol": requested,
                "price": price,
                "currency": instrument_currencies[requested].upper(),
                "data_date": normalized_date,
            }
        )
    return rows


def extract_quote_rows(
    raw: Mapping[str, object],
    instrument_currencies: Dict[str, str],
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for dto in _dto_list(raw):
        symbol = str(dto.get("code") or "").strip()
        if symbol not in instrument_currencies:
            continue
        table = dto.get("rawTable") or dto.get("table")
        name_map = dto.get("nameMap")
        if not isinstance(table, Mapping) or not isinstance(name_map, Mapping):
            continue
        matrix_rows = _matrix_quote_rows(dto, table, instrument_currencies)
        if matrix_rows:
            rows.extend(matrix_rows)
            continue
        price = _indicator(table, name_map, PRICE_LABELS)
        data_date = _indicator(table, name_map, DATE_LABELS)
        if not data_date:
            headers = table.get("headName")
            data_date = _first(headers)
        if not price or not data_date:
            continue
        rows.append(
            {
                "symbol": symbol,
                "price": price,
                "currency": instrument_currencies[symbol].upper(),
                "data_date": _normalize_date(data_date),
            }
        )
    return rows
