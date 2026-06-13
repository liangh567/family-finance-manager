from typing import Dict, Iterable, List, Mapping


def text(name: str) -> Dict[str, object]:
    return {"type": "text", "name": name}


def number(name: str, precision: int = 2) -> Dict[str, object]:
    return {
        "type": "number",
        "name": name,
        "style": {
            "type": "plain",
            "precision": precision,
            "percentage": False,
            "thousands_separator": True,
        },
    }


def select(name: str, options: Iterable[str]) -> Dict[str, object]:
    return {
        "type": "select",
        "name": name,
        "multiple": False,
        "options": [{"name": option} for option in options],
    }


def datetime_field(name: str, with_time: bool = False) -> Dict[str, object]:
    return {
        "type": "datetime",
        "name": name,
        "style": {"format": "yyyy-MM-dd HH:mm" if with_time else "yyyy-MM-dd"},
    }


def link(name: str, table: str) -> Dict[str, object]:
    return {
        "type": "link",
        "name": name,
        "link_table": table,
        "bidirectional": False,
    }


TABLES: List[Dict[str, object]] = [
    {
        "name": "家庭成员",
        "fields": [
            text("成员名称"),
            text("飞书OpenID"),
            select("角色", ["admin", "reader"]),
            select("归属类型", ["个人", "家庭共同"]),
            {"type": "checkbox", "name": "启用"},
        ],
        "views": [{"name": "全部成员", "type": "grid"}],
    },
    {
        "name": "账户",
        "fields": [
            text("账户名称"),
            select("账户类型", ["银行", "券商", "基金平台", "其他"]),
            link("归属成员", "家庭成员"),
            select("币种", ["CNY", "HKD", "USD"]),
            number("现金余额", 4),
            {"type": "checkbox", "name": "结算账户"},
            {"type": "checkbox", "name": "启用"},
            datetime_field("余额日期"),
        ],
        "views": [{"name": "启用账户", "type": "grid"}],
    },
    {
        "name": "金融标的",
        "fields": [
            text("标的名称"),
            text("标准代码"),
            select(
                "资产类别",
                ["债券基金", "股票基金", "A股", "港股", "美股"],
            ),
            select("市场", ["CN", "HK", "US", "FUND"]),
            select("币种", ["CNY", "HKD", "USD"]),
            text("妙想查询标识"),
            {"type": "checkbox", "name": "启用"},
        ],
        "views": [{"name": "启用标的", "type": "grid"}],
    },
    {
        "name": "交易记录",
        "fields": [
            text("交易编号"),
            datetime_field("交易日期"),
            select(
                "交易类型",
                ["买入", "卖出", "申购", "赎回", "分红", "利息", "转账", "冲销"],
            ),
            link("账户", "账户"),
            link("结算账户", "账户"),
            link("归属成员", "家庭成员"),
            link("金融标的", "金融标的"),
            number("数量", 4),
            number("单价", 4),
            select("币种", ["CNY", "HKD", "USD"]),
            number("金额", 4),
            number("手续费", 4),
            select("资金流分类", ["内部变动", "外部流入", "外部流出"]),
            text("冲销原交易"),
            text("操作编号"),
            text("备注"),
        ],
        "views": [{"name": "最近交易", "type": "grid"}],
    },
    {
        "name": "持仓",
        "fields": [
            text("持仓键"),
            link("账户", "账户"),
            link("归属成员", "家庭成员"),
            link("金融标的", "金融标的"),
            number("数量", 4),
            number("总成本", 4),
            number("平均成本", 4),
            number("已实现盈亏", 4),
            datetime_field("更新时间", True),
            {"type": "checkbox", "name": "启用"},
        ],
        "views": [{"name": "当前持仓", "type": "grid"}],
    },
    {
        "name": "负债",
        "fields": [
            text("负债名称"),
            select("负债类型", ["房贷", "借款", "其他"]),
            link("归属成员", "家庭成员"),
            select("币种", ["CNY", "HKD", "USD"]),
            number("当前余额", 4),
            datetime_field("余额日期"),
            {"type": "checkbox", "name": "启用"},
            text("备注"),
        ],
        "views": [{"name": "当前负债", "type": "grid"}],
    },
    {
        "name": "行情快照",
        "fields": [
            text("行情键"),
            link("金融标的", "金融标的"),
            number("原始价格", 4),
            number("估值价格", 4),
            select("币种", ["CNY", "HKD", "USD"]),
            datetime_field("数据日期"),
            datetime_field("抓取时间", True),
            text("数据来源"),
            select("质量状态", ["VALID", "STALE", "PENDING_REVIEW"]),
        ],
        "views": [{"name": "最近行情", "type": "grid"}],
    },
    {
        "name": "家庭每日快照",
        "fields": [
            text("快照键"),
            datetime_field("估值日期"),
            number("总资产", 4),
            number("总负债", 4),
            number("净资产", 4),
            number("净资产变化", 4),
            number("市场价格影响", 4),
            number("汇率影响", 4),
            number("利息分红", 4),
            number("外部净流入", 4),
            number("负债变化", 4),
            number("未解释差额", 4),
            text("分类汇总JSON"),
            text("数据质量JSON"),
            select("快照状态", ["OFFICIAL", "FAILED", "DRAFT"]),
            number("版本", 0),
        ],
        "views": [{"name": "正式快照", "type": "grid"}],
    },
    {
        "name": "操作日志",
        "fields": [
            text("操作编号"),
            select("动作", ["建账", "交易", "调整", "查询", "纠错", "每日估值"]),
            text("操作者OpenID"),
            datetime_field("生效日期"),
            select(
                "状态",
                [
                    "PREVIEWED",
                    "CONFIRMED",
                    "APPLYING",
                    "COMPLETED",
                    "RECOVERY_REQUIRED",
                ],
            ),
            text("预览摘要"),
            text("请求JSON"),
            text("已完成步骤JSON"),
            text("结果JSON"),
            text("错误信息"),
            datetime_field("更新时间", True),
        ],
        "views": [
            {"name": "待恢复操作", "type": "grid"},
            {"name": "全部操作", "type": "grid"},
        ],
    },
]


def validate_schema(tables: Iterable[Mapping[str, object]]) -> None:
    table_list = list(tables)
    names = [str(table.get("name", "")) for table in table_list]
    if len(names) != len(set(names)) or any(not name for name in names):
        raise ValueError("Table names must be non-empty and unique")
    if len(table_list) != 9:
        raise ValueError("Family finance Base must contain exactly nine tables")
    name_set = set(names)
    for table in table_list:
        fields = table.get("fields")
        if not isinstance(fields, list) or not fields:
            raise ValueError(f"Table {table['name']} must have fields")
        for field in fields:
            if field.get("type") == "link" and field.get("link_table") not in name_set:
                raise ValueError(
                    f"Field {field.get('name')} links to an unknown table"
                )
