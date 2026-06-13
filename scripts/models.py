from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List


@dataclass(frozen=True)
class LedgerEntry:
    account: str
    owner: str
    currency: str
    amount: Decimal
    flow_class: str
    instrument: str = ""
    quantity: Decimal = Decimal("0")
    unit_price: Decimal = Decimal("0")
    fee: Decimal = Decimal("0")


@dataclass
class OperationPlan:
    operation_id: str
    action: str
    actor_open_id: str
    effective_date: date
    entries: List[LedgerEntry]
    preview: str
    status: str = "PREVIEWED"
    completed_steps: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MarketQuote:
    symbol: str
    price: Decimal
    valuation_price: Decimal
    currency: str
    data_date: date
    fetched_at: datetime
    source: str
    quality: str


@dataclass(frozen=True)
class DailySnapshot:
    valuation_date: date
    total_assets: Decimal
    total_liabilities: Decimal
    net_worth: Decimal
    change: Decimal
    attribution: Dict[str, Decimal]
    category_totals: Dict[str, Decimal]
    quality_warnings: List[str]
