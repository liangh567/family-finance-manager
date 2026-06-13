from decimal import Decimal

from models import DailySnapshot


LABELS = {
    "market": "市场价格影响",
    "fx": "汇率影响",
    "income": "利息/分红",
    "external_flow": "家庭外部净流入",
    "liability": "负债变化",
    "unexplained": "未解释差额",
}


def _money(value: Decimal) -> str:
    return f"CNY {value:,.2f}"


def render_daily_report(snapshot: DailySnapshot) -> str:
    lines = [
        f"# 家庭净资产日报 | {snapshot.valuation_date.isoformat()}",
        "",
        f"- 总资产：{_money(snapshot.total_assets)}",
        f"- 总负债：{_money(snapshot.total_liabilities)}",
        f"- 净资产：{_money(snapshot.net_worth)}",
        f"- 较上次变化：{_money(snapshot.change)}",
        "",
        "## 变化归因",
    ]
    for key in (
        "market",
        "fx",
        "income",
        "external_flow",
        "liability",
        "unexplained",
    ):
        lines.append(f"- {LABELS[key]}：{_money(snapshot.attribution[key])}")

    lines.extend(["", "## 资产配置"])
    for category, value in sorted(
        snapshot.category_totals.items(), key=lambda item: item[1], reverse=True
    ):
        lines.append(f"- {category}：{_money(value)}")

    if snapshot.quality_warnings:
        lines.extend(["", "## 数据质量提示"])
        lines.extend(f"- {warning}" for warning in snapshot.quality_warnings)

    lines.extend(["", "> 仅用于家庭财务记录，不构成投资建议。"])
    return "\n".join(lines)
