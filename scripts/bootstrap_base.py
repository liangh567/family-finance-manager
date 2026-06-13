import argparse
import json
import shlex
import subprocess
from typing import Dict, List, Mapping, Optional, Sequence

from base_schema import TABLES, validate_schema


def _table_argvs(
    base_token: str,
    identity: str,
    existing_names: Sequence[str] = (),
) -> List[List[str]]:
    commands: List[List[str]] = []
    existing = set(existing_names)
    for table in TABLES:
        if table["name"] in existing:
            continue
        fields = [field for field in table["fields"] if field["type"] != "link"]
        commands.append(
            [
                "lark-cli",
                "base",
                "+table-create",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--name",
                str(table["name"]),
                "--fields",
                json.dumps(fields, ensure_ascii=False),
                "--view",
                json.dumps(table["views"], ensure_ascii=False),
            ]
        )
    return commands


def _link_argvs(
    base_token: str,
    identity: str,
    existing_fields: Optional[Mapping[str, Sequence[str]]] = None,
) -> List[List[str]]:
    existing_fields = existing_fields or {}
    commands: List[List[str]] = []
    for table in TABLES:
        for field in table["fields"]:
            if field["type"] != "link":
                continue
            if field["name"] in set(existing_fields.get(str(table["name"]), ())):
                continue
            commands.append(
                [
                    "lark-cli",
                    "base",
                    "+field-create",
                    "--as",
                    identity,
                    "--base-token",
                    base_token,
                    "--table-id",
                    str(table["name"]),
                    "--json",
                    json.dumps(field, ensure_ascii=False),
                ]
            )
    return commands


def _missing_field_argvs(
    base_token: str,
    identity: str,
    existing_fields: Mapping[str, Sequence[str]],
) -> List[List[str]]:
    commands: List[List[str]] = []
    for table in TABLES:
        table_name = str(table["name"])
        existing = set(existing_fields.get(table_name, ()))
        for field in table["fields"]:
            if field["name"] in existing:
                continue
            commands.append(
                [
                    "lark-cli",
                    "base",
                    "+field-create",
                    "--as",
                    identity,
                    "--base-token",
                    base_token,
                    "--table-id",
                    table_name,
                    "--json",
                    json.dumps(field, ensure_ascii=False),
                ]
            )
    return commands


def _missing_view_argvs(
    base_token: str,
    identity: str,
    existing_views: Mapping[str, Sequence[str]],
) -> List[List[str]]:
    commands: List[List[str]] = []
    for table in TABLES:
        table_name = str(table["name"])
        existing = set(existing_views.get(table_name, ()))
        missing = [view for view in table["views"] if view["name"] not in existing]
        if not missing:
            continue
        commands.append(
            [
                "lark-cli",
                "base",
                "+view-create",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                table_name,
                "--json",
                json.dumps(missing, ensure_ascii=False),
            ]
        )
    return commands


def _default_table_delete_argv(
    base_token: str,
    identity: str,
    tables: Sequence[Mapping[str, object]],
    is_empty: bool,
) -> List[str]:
    if not is_empty:
        return []
    for table in tables:
        if table.get("name") == "数据表" and table.get("id"):
            return [
                "lark-cli",
                "base",
                "+table-delete",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                str(table["id"]),
                "--yes",
            ]
    return []


def _records_are_empty(result: Mapping[str, object]) -> bool:
    data = result.get("data")
    if not isinstance(data, Mapping):
        return False
    for key in ("records", "items", "data"):
        records = data.get(key)
        if isinstance(records, list):
            return not records
    for key in ("total", "count"):
        count = data.get(key)
        if isinstance(count, int):
            return count == 0
    return False


def _view_argvs(base_token: str, identity: str) -> List[List[str]]:
    filters = [
        ("账户", "启用账户", {"logic": "and", "conditions": [["启用", "==", True]]}),
        (
            "金融标的",
            "启用标的",
            {"logic": "and", "conditions": [["启用", "==", True]]},
        ),
        ("持仓", "当前持仓", {"logic": "and", "conditions": [["启用", "==", True]]}),
        ("负债", "当前负债", {"logic": "and", "conditions": [["启用", "==", True]]}),
        (
            "家庭每日快照",
            "正式快照",
            {"logic": "and", "conditions": [["快照状态", "intersects", ["OFFICIAL"]]]},
        ),
        (
            "操作日志",
            "待恢复操作",
            {
                "logic": "and",
                "conditions": [["状态", "intersects", ["RECOVERY_REQUIRED"]]],
            },
        ),
    ]
    sorts = [
        ("交易记录", "最近交易", [{"field": "交易日期", "desc": True}]),
        ("行情快照", "最近行情", [{"field": "数据日期", "desc": True}]),
        ("家庭每日快照", "正式快照", [{"field": "估值日期", "desc": True}]),
        ("操作日志", "待恢复操作", [{"field": "更新时间", "desc": True}]),
        ("操作日志", "全部操作", [{"field": "更新时间", "desc": True}]),
    ]
    commands: List[List[str]] = []
    for table, view, config in filters:
        commands.append(
            [
                "lark-cli",
                "base",
                "+view-set-filter",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                table,
                "--view-id",
                view,
                "--json",
                json.dumps(config, ensure_ascii=False),
            ]
        )
    for table, view, config in sorts:
        commands.append(
            [
                "lark-cli",
                "base",
                "+view-set-sort",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                table,
                "--view-id",
                view,
                "--json",
                json.dumps({"sort_config": config}, ensure_ascii=False),
            ]
        )
    return commands


def build_table_commands(base_token: str, identity: str) -> List[str]:
    validate_schema(TABLES)
    return [shlex.join(argv) for argv in _table_argvs(base_token, identity)]


def build_link_commands(base_token: str, identity: str) -> List[str]:
    validate_schema(TABLES)
    return [shlex.join(argv) for argv in _link_argvs(base_token, identity)]


def build_view_commands(base_token: str, identity: str) -> List[str]:
    validate_schema(TABLES)
    return [shlex.join(argv) for argv in _view_argvs(base_token, identity)]


def _run(argv: Sequence[str]) -> Mapping[str, object]:
    try:
        completed = subprocess.run(
            argv,
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        raise RuntimeError(
            f"Command failed: {shlex.join(argv)}"
            + (f"\n{detail}" if detail else "")
        ) from exc
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Command did not return JSON: {shlex.join(argv)}"
        ) from exc


def _find_base_token(result: Mapping[str, object]) -> str:
    for key in ("base_token", "app_token"):
        candidate = result.get(key)
        if isinstance(candidate, str) and candidate:
            return candidate
    for value in result.values():
        if isinstance(value, Mapping):
            try:
                return _find_base_token(value)
            except RuntimeError:
                pass
        if isinstance(value, list):
            for item in value:
                if isinstance(item, Mapping):
                    try:
                        return _find_base_token(item)
                    except RuntimeError:
                        pass
    raise RuntimeError("Base creation result did not include a Base token")


def bootstrap(name: str, identity: str) -> Dict[str, object]:
    validate_schema(TABLES)
    created = _run(
        [
            "lark-cli",
            "base",
            "+base-create",
            "--as",
            identity,
            "--name",
            name,
            "--time-zone",
            "Asia/Shanghai",
        ]
    )
    base_token = _find_base_token(created)
    provisioned = provision_existing(base_token, identity, cleanup_default=True)
    provisioned["base"] = created
    return provisioned


def provision_existing(
    base_token: str,
    identity: str,
    cleanup_default: bool = False,
) -> Dict[str, object]:
    validate_schema(TABLES)
    listed = _run(
        [
            "lark-cli",
            "base",
            "+table-list",
            "--as",
            identity,
            "--base-token",
            base_token,
            "--limit",
            "50",
        ]
    )
    data = listed.get("data")
    tables = data.get("tables", []) if isinstance(data, Mapping) else []
    existing_names = {
        str(table.get("name"))
        for table in tables
        if isinstance(table, Mapping) and table.get("name")
    }
    table_results = [
        _run(argv) for argv in _table_argvs(base_token, identity, existing_names)
    ]
    existing_fields: Dict[str, Sequence[str]] = {}
    existing_views: Dict[str, Sequence[str]] = {}
    for table in TABLES:
        table_name = str(table["name"])
        field_result = _run(
            [
                "lark-cli",
                "base",
                "+field-list",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                table_name,
                "--limit",
                "100",
            ]
        )
        field_data = field_result.get("data")
        fields = field_data.get("fields", []) if isinstance(field_data, Mapping) else []
        existing_fields[table_name] = [
            str(field.get("name"))
            for field in fields
            if isinstance(field, Mapping) and field.get("name")
        ]

        view_result = _run(
            [
                "lark-cli",
                "base",
                "+view-list",
                "--as",
                identity,
                "--base-token",
                base_token,
                "--table-id",
                table_name,
                "--limit",
                "100",
            ]
        )
        view_data = view_result.get("data")
        views = view_data.get("views", []) if isinstance(view_data, Mapping) else []
        existing_views[table_name] = [
            str(view.get("name"))
            for view in views
            if isinstance(view, Mapping) and view.get("name")
        ]

    missing_field_commands = _missing_field_argvs(
        base_token, identity, existing_fields
    )
    missing_field_results = [_run(argv) for argv in missing_field_commands]
    links_created = sum('"type": "link"' in argv[-1] for argv in missing_field_commands)
    missing_view_results = [
        _run(argv)
        for argv in _missing_view_argvs(base_token, identity, existing_views)
    ]
    view_results = [_run(argv) for argv in _view_argvs(base_token, identity)]
    default_deleted = False
    if cleanup_default:
        default_table = next(
            (
                table
                for table in tables
                if isinstance(table, Mapping)
                and table.get("name") == "数据表"
                and table.get("id")
            ),
            None,
        )
        if default_table is not None:
            records = _run(
                [
                    "lark-cli",
                    "base",
                    "+record-list",
                    "--as",
                    identity,
                    "--base-token",
                    base_token,
                    "--table-id",
                    str(default_table["id"]),
                    "--limit",
                    "1",
                ]
            )
            delete_argv = _default_table_delete_argv(
                base_token,
                identity,
                tables,
                is_empty=_records_are_empty(records),
            )
            if delete_argv:
                _run(delete_argv)
                default_deleted = True
    return {
        "base_token": base_token,
        "tables_created": len(table_results),
        "fields_created": len(missing_field_results),
        "links_created": links_created,
        "views_created": len(missing_view_results),
        "views_configured": len(view_results),
        "default_table_deleted": default_deleted,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the family finance Base")
    parser.add_argument("--name", default="家庭财务管理")
    parser.add_argument("--identity", choices=("user", "bot"), default="user")
    parser.add_argument("--base-token", help="Resume provisioning an existing Base")
    parser.add_argument(
        "--cleanup-default",
        action="store_true",
        help="Delete the empty default table named 数据表 after successful setup",
    )
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    if args.execute:
        result = (
            provision_existing(
                args.base_token,
                args.identity,
                cleanup_default=args.cleanup_default,
            )
            if args.base_token
            else bootstrap(args.name, args.identity)
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    base_command = [
        "lark-cli",
        "base",
        "+base-create",
        "--as",
        args.identity,
        "--name",
        args.name,
        "--time-zone",
        "Asia/Shanghai",
    ]
    print(shlex.join(base_command))
    for command in build_table_commands("$BASE_TOKEN", args.identity):
        print(command)
    for command in build_link_commands("$BASE_TOKEN", args.identity):
        print(command)
    for command in build_view_commands("$BASE_TOKEN", args.identity):
        print(command)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
