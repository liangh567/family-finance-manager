import argparse
import json
from typing import List


CRON_NAME = "家庭净资产日报 07:00"
DAILY_MESSAGE = (
    "读取并严格执行 "
    "/Users/lianghong/.openclaw/workspace-financial_management/skills/"
    "family-finance-manager/SKILL.md 的“每日估值与日报”流程。"
    "只使用结构化行情数据；整体行情失败时不得创建正式快照。"
)


def build_cron_args(admin_open_id: str, disabled: bool = False) -> List[str]:
    if not admin_open_id.startswith("ou_"):
        raise ValueError("Administrator destination must be a Feishu open_id")
    args = [
        "openclaw",
        "cron",
        "add",
        "--name",
        CRON_NAME,
        "--description",
        "每日家庭资产负债估值与管理员私聊日报",
        "--agent",
        "financial_management",
        "--session",
        "isolated",
        "--cron",
        "0 7 * * *",
        "--tz",
        "Asia/Shanghai",
        "--exact",
        "--message",
        DAILY_MESSAGE,
        "--timeout-seconds",
        "900",
        "--announce",
        "--channel",
        "feishu",
        "--account",
        "xiaoshuai",
        "--to",
        f"user:{admin_open_id}",
        "--json",
    ]
    if disabled:
        args.append("--disabled")
    return args


def main() -> int:
    parser = argparse.ArgumentParser(description="Build OpenClaw family finance cron")
    parser.add_argument("--admin-open-id", required=True)
    parser.add_argument("--disabled", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build_cron_args(args.admin_open_id, args.disabled), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
