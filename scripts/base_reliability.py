import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping


class BaseTokenMismatch(ValueError):
    pass


@dataclass(frozen=True)
class BaseDiagnosis:
    category: str
    retryable: bool
    retry_after_auth: bool
    guidance: str


def require_configured_token(candidate: str, configured: str) -> str:
    candidate = candidate.strip()
    configured = configured.strip()
    if not candidate or "..." in candidate or "…" in candidate:
        raise BaseTokenMismatch("Base token is empty or abbreviated")
    if candidate != configured:
        raise BaseTokenMismatch("Base token does not exactly match config.local.json")
    return configured


def _error_text(error: Mapping[str, Any]) -> str:
    parts = []
    for key in ("code", "type", "message", "msg", "error"):
        value = error.get(key)
        if isinstance(value, (str, int)):
            parts.append(str(value))
        elif isinstance(value, Mapping):
            parts.append(_error_text(value))
    return " ".join(parts).upper()


def classify_base_error(error: Mapping[str, Any]) -> BaseDiagnosis:
    text = _error_text(error)
    if "1254291" in text:
        return BaseDiagnosis(
            category="TRANSIENT_CONFLICT",
            retryable=True,
            retry_after_auth=False,
            guidance="Serialize writes, wait briefly, then retry the same request once.",
        )
    if (
        "AUTHENTICATION" in text
        or "TOKEN_MISSING" in text
        or "NEED_USER_AUTHORIZATION" in text
    ):
        return BaseDiagnosis(
            category="AUTHENTICATION",
            retryable=False,
            retry_after_auth=True,
            guidance="Run the OAuth flow for the same user connector and application.",
        )
    if "91403" in text or "PERMISSION" in text or "FORBIDDEN" in text:
        return BaseDiagnosis(
            category="PERMISSION",
            retryable=False,
            retry_after_auth=True,
            guidance="Use the user-identity permission recovery flow; do not switch to bot.",
        )
    if "NOTEXIST" in text or "NOT FOUND" in text or "125404" in text:
        return BaseDiagnosis(
            category="RESOURCE_OR_IDENTIFIER",
            retryable=False,
            retry_after_auth=False,
            guidance=(
                "Reload the full configured token and real table ID, then read the "
                "Base with the same identifiers. Do not revoke OAuth or migrate data."
            ),
        )
    if "1254015" in text or "TYPE MISMATCH" in text:
        return BaseDiagnosis(
            category="CELL_VALUE",
            retryable=False,
            retry_after_auth=False,
            guidance="Reload field types and correct the CellValue payload.",
        )
    return BaseDiagnosis(
        category="UNKNOWN",
        retryable=False,
        retry_after_auth=False,
        guidance="Preserve the raw error and stop before changing auth or data.",
    )


def require_record_id(result: Mapping[str, Any]) -> str:
    candidates = [result]
    for key in ("record", "data"):
        value = result.get(key)
        if isinstance(value, Mapping):
            candidates.append(value)
            nested = value.get("record")
            if isinstance(nested, Mapping):
                candidates.append(nested)
    for candidate in candidates:
        for key in ("record_id", "id"):
            value = candidate.get(key)
            if isinstance(value, str) and value:
                return value
    raise ValueError("Write result did not include record_id; verify by business key")


def _read_json(path: str) -> Mapping[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError("Input JSON must be an object")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Guard Base write result handling")
    subparsers = parser.add_subparsers(dest="command", required=True)

    classify = subparsers.add_parser("classify")
    classify.add_argument("--input", required=True)

    verify = subparsers.add_parser("verify-write")
    verify.add_argument("--input", required=True)

    args = parser.parse_args()
    payload = _read_json(args.input)
    if args.command == "classify":
        print(json.dumps(asdict(classify_base_error(payload)), ensure_ascii=False))
        return 0
    print(json.dumps({"record_id": require_record_id(payload)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
