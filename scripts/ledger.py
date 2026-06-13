from dataclasses import dataclass
from decimal import Decimal


class LedgerError(ValueError):
    pass


class InsufficientCash(LedgerError):
    pass


class InsufficientPosition(LedgerError):
    pass


@dataclass(frozen=True)
class Position:
    quantity: Decimal
    total_cost: Decimal

    @property
    def average_cost(self) -> Decimal:
        if self.quantity == 0:
            return Decimal("0")
        return self.total_cost / self.quantity


@dataclass(frozen=True)
class TradeResult:
    position: Position
    cash_balance: Decimal
    realized_pnl: Decimal


def apply_trade(
    position: Position,
    cash_balance: Decimal,
    side: str,
    quantity: Decimal,
    unit_price: Decimal,
    fee: Decimal,
) -> TradeResult:
    if quantity <= 0 or unit_price < 0 or fee < 0:
        raise LedgerError("Quantity must be positive and price/fee non-negative")

    side = side.upper()
    gross = quantity * unit_price

    if side == "BUY":
        cash_required = gross + fee
        if cash_required > cash_balance:
            raise InsufficientCash("Settlement account has insufficient cash")
        new_position = Position(
            quantity=position.quantity + quantity,
            total_cost=position.total_cost + cash_required,
        )
        return TradeResult(
            position=new_position,
            cash_balance=cash_balance - cash_required,
            realized_pnl=Decimal("0"),
        )

    if side == "SELL":
        if quantity > position.quantity:
            raise InsufficientPosition("Position quantity is insufficient")
        removed_cost = position.average_cost * quantity
        net_proceeds = gross - fee
        remaining_quantity = position.quantity - quantity
        remaining_cost = position.total_cost - removed_cost
        if remaining_quantity == 0:
            remaining_cost = Decimal("0")
        return TradeResult(
            position=Position(remaining_quantity, remaining_cost),
            cash_balance=cash_balance + net_proceeds,
            realized_pnl=net_proceeds - removed_cost,
        )

    raise LedgerError(f"Unsupported trade side: {side}")
