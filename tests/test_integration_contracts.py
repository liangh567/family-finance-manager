import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from base_schema import TABLES, validate_schema
from cron_config import build_cron_args
from market_data import MarketDataError
from mx_adapter import extract_quote_rows
from validate_operation import validate_operation


class IntegrationContractsTest(unittest.TestCase):
    def test_base_schema_has_nine_tables_and_valid_links(self):
        validate_schema(TABLES)
        self.assertEqual(
            {
                "家庭成员",
                "账户",
                "金融标的",
                "交易记录",
                "持仓",
                "负债",
                "行情快照",
                "家庭每日快照",
                "操作日志",
            },
            {table["name"] for table in TABLES},
        )

    def test_mx_raw_response_extracts_structured_quote(self):
        raw = {
            "code": 200,
            "status": 200,
            "data": {
                "searchDataResultDTO": {
                    "dataTableDTOList": [
                        {
                            "code": "AAPL",
                            "entityName": "Apple",
                            "table": {
                                "p": ["200.50"],
                                "d": ["2026-06-12"],
                                "headName": ["最新"],
                            },
                            "nameMap": {"p": "最新价", "d": "交易日期"},
                        }
                    ]
                }
            },
        }

        rows = extract_quote_rows(raw, {"AAPL": "USD"})

        self.assertEqual(
            [
                {
                    "symbol": "AAPL",
                    "price": "200.50",
                    "currency": "USD",
                    "data_date": "2026-06-12",
                }
            ],
            rows,
        )

    def test_mx_matrix_response_extracts_multiple_quotes_and_aliases(self):
        raw = {
            "code": 200,
            "status": 200,
            "data": {
                "searchDataResultDTO": {
                    "dataTableDTOList": [
                        {
                            "code": "600519.SH",
                            "entityName": "收盘价",
                            "nameMap": {"325898": "收盘价"},
                            "rawTable": {
                                "贵州茅台(600519.SH)": ["1291.91", "1279.0"],
                                "腾讯控股(00700.HK)": ["463.6", "457.2"],
                                "英伟达(NVDA.O)": ["205.19", "204.87"],
                                "headName": ["2026-06-12", "2026-06-11"],
                            },
                        }
                    ]
                }
            },
        }

        rows = extract_quote_rows(
            raw,
            {"600519.SH": "CNY", "0700.HK": "HKD", "NVDA": "USD"},
        )

        self.assertEqual(
            [
                {
                    "symbol": "600519.SH",
                    "price": "1291.91",
                    "currency": "CNY",
                    "data_date": "2026-06-12",
                },
                {
                    "symbol": "0700.HK",
                    "price": "463.6",
                    "currency": "HKD",
                    "data_date": "2026-06-12",
                },
                {
                    "symbol": "NVDA",
                    "price": "205.19",
                    "currency": "USD",
                    "data_date": "2026-06-12",
                },
            ],
            rows,
        )

    def test_mx_business_failure_cannot_fall_back_to_a_formal_snapshot(self):
        with self.assertRaisesRegex(MarketDataError, "business error"):
            extract_quote_rows(
                {"code": 500, "status": 500, "data": {}},
                {"AAPL": "USD"},
            )

    def test_operation_payload_requires_preview_and_entries(self):
        payload = {
            "operation_id": "FM-20260613-0001",
            "action": "交易",
            "actor_open_id": "ou_admin",
            "effective_date": "2026-06-13",
            "preview": "买入 AAPL 10 股",
            "entries": [
                {
                    "account": "US Broker",
                    "owner": "家庭共同",
                    "currency": "USD",
                    "amount": "-2005",
                    "flow_class": "INTERNAL_TRADE",
                }
            ],
        }

        validated = validate_operation(payload)

        self.assertEqual("PREVIEWED", validated["status"])
        self.assertEqual("FM-20260613-0001", validated["operation_id"])

    def test_operation_rejects_incomplete_ledger_entry(self):
        payload = {
            "operation_id": "FM-20260613-0002",
            "action": "调整",
            "actor_open_id": "ou_admin",
            "effective_date": "2026-06-13",
            "preview": "调整银行账户余额",
            "entries": [{"account": "Main Bank", "currency": "CNY"}],
        }

        with self.assertRaisesRegex(ValueError, "amount, flow_class"):
            validate_operation(payload)

    def test_cron_uses_existing_agent_account_and_private_dm(self):
        args = build_cron_args("ou_admin")

        self.assertIn("financial_management", args)
        self.assertIn("xiaoshuai", args)
        self.assertIn("user:ou_admin", args)
        self.assertIn("0 7 * * *", args)
        self.assertIn("Asia/Shanghai", args)


if __name__ == "__main__":
    unittest.main()
