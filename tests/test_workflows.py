import sys
import json
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from bootstrap_base import (
    _find_base_token,
    _default_table_delete_argv,
    _records_are_empty,
    _link_argvs,
    _missing_field_argvs,
    _missing_view_argvs,
    _table_argvs,
    build_link_commands,
    build_table_commands,
    build_view_commands,
    provision_existing,
)
from seed_acceptance_base import build_acceptance_days
from daily_job import build_daily_snapshot, prepare_market_queries
from normalize_market_data import _previous


class WorkflowTest(unittest.TestCase):
    def test_base_commands_create_all_tables_then_links(self):
        table_commands = build_table_commands("bas_test", "user")
        link_commands = build_link_commands("bas_test", "user")

        self.assertEqual(9, len(table_commands))
        self.assertTrue(all("+table-create" in command for command in table_commands))
        self.assertTrue(all('"type": "link"' not in command for command in table_commands))
        self.assertGreater(len(link_commands), 0)
        self.assertTrue(all("+field-create" in command for command in link_commands))

    def test_view_commands_add_filters_and_descending_dates(self):
        commands = build_view_commands("bas_test", "user")

        self.assertTrue(any("+view-set-filter" in command for command in commands))
        self.assertTrue(any("+view-set-sort" in command for command in commands))
        self.assertTrue(any("RECOVERY_REQUIRED" in command for command in commands))
        self.assertTrue(any("OFFICIAL" in command for command in commands))
        sort_commands = [
            command for command in commands if "+view-set-sort" in command
        ]
        for command in sort_commands:
            payload = json.loads(command.split("--json ", 1)[1].strip("'"))
            self.assertIn("sort_config", payload)
            self.assertIsInstance(payload["sort_config"], list)

    def test_base_token_is_found_in_nested_cli_response(self):
        self.assertEqual(
            "bas_nested",
            _find_base_token({"data": {"base": {"app_token": "bas_nested"}}}),
        )

    @patch("bootstrap_base._run", return_value={"ok": True})
    def test_existing_base_resume_does_not_create_another_base(self, run):
        result = provision_existing("bas_existing", "user")

        self.assertEqual(9, result["tables_created"])
        self.assertTrue(all("+base-create" not in call.args[0] for call in run.call_args_list))

    def test_existing_tables_are_skipped_during_resume(self):
        commands = _table_argvs(
            "bas_existing",
            "user",
            existing_names={"家庭成员", "账户"},
        )

        joined = [" ".join(command) for command in commands]
        self.assertEqual(7, len(commands))
        self.assertTrue(all("--name 家庭成员" not in command for command in joined))
        self.assertTrue(all("--name 账户" not in command for command in joined))

    def test_existing_link_fields_are_skipped_during_resume(self):
        commands = _link_argvs(
            "bas_existing",
            "user",
            existing_fields={"账户": {"归属成员"}},
        )

        self.assertTrue(
            all(
                not (
                    command[command.index("--table-id") + 1] == "账户"
                    and "归属成员" in command[-1]
                )
                for command in commands
            )
        )

    def test_missing_non_link_fields_are_added_during_resume(self):
        commands = _missing_field_argvs(
            "bas_existing",
            "user",
            existing_fields={"家庭每日快照": {"快照键", "估值日期"}},
        )

        snapshot_commands = [
            command
            for command in commands
            if command[command.index("--table-id") + 1] == "家庭每日快照"
        ]
        self.assertTrue(any("快照状态" in command[-1] for command in snapshot_commands))
        self.assertTrue(any("未解释差额" in command[-1] for command in snapshot_commands))

    def test_only_missing_views_are_created(self):
        commands = _missing_view_argvs(
            "bas_existing",
            "user",
            existing_views={"家庭每日快照": {"Grid View"}},
        )

        self.assertTrue(
            any(
                command[command.index("--table-id") + 1] == "家庭每日快照"
                and "正式快照" in command[-1]
                for command in commands
            )
        )

    def test_only_known_empty_default_table_is_selected_for_cleanup(self):
        command = _default_table_delete_argv(
            "bas_existing",
            "user",
            [
                {"id": "tbl_default", "name": "数据表"},
                {"id": "tbl_member", "name": "家庭成员"},
            ],
            is_empty=True,
        )

        self.assertEqual("tbl_default", command[command.index("--table-id") + 1])
        self.assertIn("--yes", command)

    def test_default_table_with_records_is_never_deleted(self):
        command = _default_table_delete_argv(
            "bas_existing",
            "user",
            [{"id": "tbl_default", "name": "数据表"}],
            is_empty=False,
        )

        self.assertEqual([], command)

    def test_old_cli_empty_record_shape_is_recognized(self):
        self.assertTrue(_records_are_empty({"data": {"data": []}}))
        self.assertFalse(
            _records_are_empty({"data": {"data": [{"record_id": "rec_1"}]}})
        )

    def test_market_queries_use_batches_of_at_most_five(self):
        instruments = [
            {"symbol": f"S{i}", "query_name": f"标的{i}", "currency": "CNY"}
            for i in range(12)
        ]

        requests = prepare_market_queries(instruments)

        self.assertEqual([5, 5, 2], [len(item["symbols"]) for item in requests])
        self.assertTrue(all("最新价" in item["query"] for item in requests))
        self.assertTrue(all("交易日期" in item["query"] for item in requests))

    def test_acceptance_dataset_has_three_reconciled_days(self):
        days = build_acceptance_days()

        self.assertEqual(3, len(days))
        self.assertTrue(
            all(day["snapshot"].change == sum(day["snapshot"].attribution.values()) for day in days)
        )
        qualities = {
            quote["quality"] for day in days for quote in day["quotes"]
        }
        self.assertIn("STALE", qualities)
        self.assertIn("PENDING_REVIEW", qualities)

    def test_daily_snapshot_rejects_missing_previous_net_worth(self):
        with self.assertRaises(ValueError):
            build_daily_snapshot(
                {
                    "valuation_date": "2026-06-13",
                    "cash_accounts": [],
                    "holdings": [],
                    "liabilities": [],
                    "fx_to_cny": {"CNY": "1"},
                    "attribution": {},
                }
            )

    def test_previous_quotes_restore_decimal_values(self):
        restored = _previous(
            {
                "AAPL": {
                    "price": "200.5",
                    "valuation_price": "199.5",
                    "currency": "USD",
                    "data_date": "2026-06-12",
                    "fetched_at": "2026-06-13T00:00:00+00:00",
                    "source": "mx-finance-data",
                    "quality": "VALID",
                }
            }
        )

        self.assertEqual("Decimal", type(restored["AAPL"].price).__name__)


if __name__ == "__main__":
    unittest.main()
