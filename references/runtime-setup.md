# Runtime Setup

## Existing Runtime

- Agent: `financial_management`
- Feishu account: `xiaoshuai`
- Skill directory:
  `/Users/lianghong/.openclaw/workspace-financial_management/skills`
- Market-data dependency: `mx-finance-data`

Do not create another agent or replace the existing multi-account bindings.

## Base Initialization

1. Confirm `lark-cli` authentication and the target identity.
2. Run `bootstrap_base.py` without `--execute` to review commands.
3. Run with `--execute` to create the dedicated Base.
   If creation is interrupted after the Base exists, resume idempotently:

   ```bash
   python3 {baseDir}/scripts/bootstrap_base.py \
     --execute \
     --identity user \
     --base-token "$BASE_TOKEN" \
     --cleanup-default
   ```

4. Grant the `xiaoshuai` application access if the Base was created under user
   identity.
5. Put the returned Base token and member roles in untracked
   `config.local.json`.
6. Use Base table/field list tools to verify all nine tables and links.

Production Feishu conversations must use the OpenClaw user-identity Base
connector described in `base-write-reliability.md`. Do not fall back to
`lark-cli --as bot`; this Base has been observed to allow bot reads while
rejecting bot writes with `91403`.

## Cron

Preview cron arguments:

```bash
python3 {baseDir}/scripts/cron_config.py --admin-open-id ou_xxx
```

The generated job is:

- Name: `家庭净资产日报 07:00`
- Schedule: `0 7 * * *`
- Timezone: `Asia/Shanghai`
- Agent: `financial_management`
- Session: `isolated`
- Account: `xiaoshuai`
- Delivery: administrator DM `user:ou_xxx`

Create the job only after the production Base, `config.local.json`, and a manual
daily run have succeeded. If Gateway commands return websocket close `1006`,
verify gateway status/listener and restart the configured LaunchAgent before
retrying; do not edit cron storage JSON directly.

## Acceptance Run

Before enabling production cron:

1. Create a test Base.
2. Load synthetic CNY, HKD, and USD accounts; fund, A/H/US positions; and one
   liability.
3. Run three valuation dates including a stale quote and a quarantined jump.
4. Verify repeated operation IDs and repeated valuation dates do not duplicate
   records.
5. Verify reader and unknown-user denials.
6. Perform one manual report delivery to the administrator DM.

The deterministic acceptance fixture performs steps 2 and 3 and refuses any
day whose attribution does not reconcile:

```bash
python3 {baseDir}/scripts/seed_acceptance_base.py \
  --base-token "$TEST_BASE_TOKEN"

python3 {baseDir}/scripts/seed_acceptance_base.py \
  --execute \
  --identity user \
  --base-token "$TEST_BASE_TOKEN"
```
