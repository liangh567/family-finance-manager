# Base Write Reliability

## Confirmed Production Path

- Base token source: `config.local.json` only.
- Identity: current Feishu user identity only.
- Record reads and writes: `feishu_bitable_app_table_record`.
- Schema reads: the matching `feishu_bitable_app*` read tools.
- `lark-cli` is for setup and controlled acceptance runs, not live production
  writes from a Feishu conversation.

Never copy a token from assistant text. The token passed to every tool call must
exactly equal the full configured value and must not contain `...` or `…`.

Feishu `open_id` values are application-scoped. The OpenClaw `xiaoshuai`
connector and `lark-cli` can legitimately report different IDs for the same
person. Never compare those IDs, rewrite the allowlist from a CLI ID, or infer
that the user changed.

## Write Protocol

1. Reload the full configured token.
2. Read the target table and fields with the same user identity.
3. Search the business key before creating; use the existing `record_id` when
   updating.
4. Execute one write at a time.
5. Require a returned `record_id`.
6. Read by business key and compare the critical fields.
7. Only then append the step to `已完成步骤JSON`.

If the write response is missing or ambiguous, perform step 6 before retrying.
Never repeat a create merely because the first response was unclear.

## Error Decisions

| Error | Meaning | Action |
| --- | --- | --- |
| `NOTEXIST`, `not found` | Resource or identifier mismatch | Reload full token and real table ID; read with the same identity |
| `need_user_authorization`, `token_missing` | Connector authentication expired or missing | Authorize the same user connector and application |
| `91403`, `permission`, `forbidden` | Permission failure | Run user-identity permission recovery; do not switch to bot |
| `1254291` | Concurrent write conflict | Keep writes serial, wait briefly, retry once |
| `1254015` | CellValue type mismatch | Reload field types and repair payload |
| Missing `record_id` | Uncertain result | Read by business key before deciding whether to retry |

`NOTEXIST` alone must not trigger OAuth revocation, repeated authorization,
Gateway restart, collaborator changes, Base creation, or migration.

## Completion Rule

A tool call returning without `isError` is not enough. A step succeeds only when
the write returns a `record_id` and the business-key readback matches. The whole
operation is `COMPLETED` only after all expected records pass that check.
