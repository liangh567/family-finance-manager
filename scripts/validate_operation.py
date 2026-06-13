import argparse
import json
import re
from datetime import date
from typing import Dict, Mapping


VALID_ACTIONS = {"建账", "交易", "调整", "查询", "纠错", "每日估值"}
OPERATION_ID = re.compile(r"^FM-\d{8}-\d{4}$")


def validate_operation(payload: Mapping[str, object]) -> Dict[str, object]:
    required = (
        "operation_id",
        "action",
        "actor_open_id",
        "effective_date",
        "preview",
        "entries",
    )
    missing = [name for name in required if payload.get(name) in (None, "")]
    if missing:
        raise ValueError("Missing operation fields: " + ", ".join(missing))
    operation_id = str(payload["operation_id"])
    if not OPERATION_ID.match(operation_id):
        raise ValueError("operation_id must match FM-YYYYMMDD-NNNN")
    if payload["action"] not in VALID_ACTIONS:
        raise ValueError("Unsupported operation action")
    date.fromisoformat(str(payload["effective_date"]))
    if not isinstance(payload["entries"], list) or not payload["entries"]:
        raise ValueError("Operation must contain at least one ledger entry")
    required_entry_fields = ("account", "currency", "amount", "flow_class")
    for index, entry in enumerate(payload["entries"], start=1):
        if not isinstance(entry, Mapping):
            raise ValueError(f"Ledger entry {index} must be an object")
        missing_entry_fields = [
            name for name in required_entry_fields if entry.get(name) in (None, "")
        ]
        if missing_entry_fields:
            raise ValueError(
                f"Ledger entry {index} missing fields: "
                + ", ".join(missing_entry_fields)
            )
    result = dict(payload)
    result["status"] = "PREVIEWED"
    result["completed_steps"] = []
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a family finance operation")
    parser.add_argument("input", help="Operation JSON file")
    args = parser.parse_args()
    with open(args.input, encoding="utf-8") as handle:
        payload = json.load(handle)
    print(json.dumps(validate_operation(payload), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
