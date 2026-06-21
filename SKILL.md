---
name: family-finance-manager
description: >
  管理单一家庭的资产负债、银行现金、基金、A股、港股、美股、投资交易、
  当前持仓和每日净资产估值。数据存放在飞书多维表格，人工写入必须预览确认，
  行情通过现有 mx-finance-data 获取结构化结果。用户提到家庭财务、家庭资产、
  家庭负债、净资产、建账、买入卖出、更新存款或贷款余额、持仓盈亏、
  每日估值或家庭财务日报时使用。
---

# 家庭财务管理

## 强制规则

1. 只服务 `config.local.json` 配置的单一家庭和白名单成员。
2. 查询前验证角色；人工新增、修改、冲销和配置只能由 `admin` 执行。
3. 人工写入必须先生成 `PREVIEWED` 操作并展示影响，收到明确“确认”后才能写入。
4. 不直接修改或删除已确认交易；纠错使用冲销记录。
5. 不用模型心算持仓成本、现金联动、汇率折算或盈亏，必须调用本 skill 的脚本。
6. 写 Base 前先读取真实表与字段结构，不猜表名、字段名或关联记录 ID。
7. 行情只使用 `mx-finance-data` 的原始结构化 JSON，不从 Markdown 回答中抽数字。
8. 自动估值只能追加行情和快照，不能修改持仓数量、成本、现金余额或负债余额。
9. 整体行情获取失败时不创建正式快照，并向管理员发送失败原因。
10. Base 生产读写固定使用当前飞书用户身份，不得切换 bot、撤销 OAuth 或迁移
    Base 来试错。
11. 回复末尾说明使用了 `family-finance-manager`；若调用行情，再同时说明使用了
    `mx-finance-data`。

## 必读参考

- 建表、字段和记录映射：读取 `references/base-schema.md`
- 对话、确认、冲销和恢复：读取 `references/conversation-contract.md`
- Base 稳定写入和错误恢复：读取 `references/base-write-reliability.md`
- 估值、行情质量和日报：读取 `references/valuation-policy.md`
- 安装、Base 初始化和 cron：读取 `references/runtime-setup.md`

## 配置

从 `{baseDir}/config.local.json` 读取 Base token、管理员 open_id、角色白名单和
日报目标。文件不存在时，停止写入并提示先根据 `config.example.json` 配置；
不得把 open_id、token 或密钥写入 `SKILL.md`、操作日志或公开回复。

每次 Base 调用前都重新读取 `base_token` 的完整值。不得使用缩略 token、聊天
历史中的 token、URL 截取结果或模型记忆中的 token；不得使用缩略 token
（例如包含 `...` 或 `…` 的值）。

open_id 是飞书应用隔离的。只使用当前 `xiaoshuai` 会话提供的 sender open_id
做白名单校验；不得拿另一套 `lark-cli` 应用返回的 open_id 与之比较，也不得据此
改写角色配置或判断“用户变了”。

## 动作路由

将用户请求归一为五类：

- `建账`：成员、账户、初始现金、初始持仓、负债。
- `交易`：买入、卖出、申购、赎回、分红、利息、转账。
- `调整`：现金余额、负债余额或盘点差异，必须记录调整原因。
- `查询`：净资产、资产配置、成员归属、市场或币种持仓、历史变化。
- `纠错`：按操作编号或交易编号创建冲销。

存在歧义时每次只追问一个必要字段。不要猜账户、归属成员、金融标的、币种、
日期、结算账户、数量、价格或费用。

## 人工写入流程

1. 使用 `scripts/access.py` 的规则验证当前飞书 `open_id`。
2. 读取相关 Base 表、字段和现有记录。
3. 生成唯一编号 `FM-YYYYMMDD-NNNN` 和完整操作 JSON。
4. 运行：

```bash
python3 {baseDir}/scripts/validate_operation.py operation.json
```

5. 交易类操作运行确定性计算：

```bash
python3 {baseDir}/scripts/calculate_ledger.py \
  --side BUY \
  --position-quantity 100 \
  --position-cost 1000 \
  --cash-balance 5000 \
  --quantity 50 \
  --unit-price 12 \
  --fee 5
```

6. 展示操作编号、记录内容、现金变化、持仓变化、费用和预计净资产影响。
7. 用户明确确认后，在操作日志中将状态从 `PREVIEWED` 更新为 `CONFIRMED`。
8. 确认操作日志记录仍为 `PREVIEWED` 后更新为 `APPLYING`，再按
   `交易事实 -> 现金 -> 持仓 -> 操作日志` 串行执行。
9. 每次写入必须取得 `record_id`，随后按业务主键回读并核对关键字段；只有回读
   一致才记录该步骤完成。响应不明确时先回读，禁止盲目重复创建。
10. 全部完成后写 `COMPLETED`。中途失败写 `RECOVERY_REQUIRED`，回复已完成步骤和
   失败原因；重试时跳过已完成步骤。
11. 同一 `operation_id` 已为 `COMPLETED` 时直接返回原结果，禁止重复写入。

## Base 工具

生产记录只使用 `feishu_bitable_app_table_record` 的当前用户身份连接器。
`feishu_bitable_app`、`feishu_bitable_app_table` 和
`feishu_bitable_app_table_field` 仅用于读取真实 Base、表和字段结构。

不要在同一操作中混用 `lark-cli --as bot`、裸 API 或其他 Base。当前生产 Base
已验证 bot 身份可读但写入会返回 `91403`；切换身份只会制造假故障。
`lark-cli` 使用独立应用和独立 OAuth，其登录状态不能证明 OpenClaw 用户连接器
是否已授权，反之亦然。

调用写工具前先读表结构。批量写入不得超过工具限制。Base 不提供跨表事务，
因此必须依赖操作日志的状态和已完成步骤恢复，不能把多次调用描述成原子事务。

遇到错误时将原始 JSON 保存到临时文件并运行：

```bash
python3 {baseDir}/scripts/base_reliability.py classify --input error.json
```

`NOTEXIST` 不等于 OAuth 失效。它优先表示 token/table ID 不完整、错误或资源定位
不一致：重新从配置读取完整 token，用同一用户身份读取 Base 和表；不得因此撤销
OAuth、要求用户重复授权、添加 bot 协作者、重启 Gateway、创建新 Base 或迁移数据。
只有明确的 `need_user_authorization` / `token_missing` 才重做同一连接器的 OAuth；
`91403`、`permission` 或 `forbidden` 进入同一用户身份的权限恢复流程。
`1254291` 表示并发写冲突，应保持串行、短暂等待后对同一请求最多重试一次。

## 每日估值与日报

1. 仅允许管理员或已配置的 07:00 cron 触发。
2. 读取启用账户、持仓、负债、标的、最近有效行情和最近正式快照。
3. 用 `scripts/daily_job.py prepare-queries` 将标的拆成最多 5 个一批。
4. 对每批调用现有 `mx-finance-data`，保存其 `_raw.json`。
5. 用 `scripts/normalize_market_data.py` 规范化价格、币种、日期和质量状态。
6. 获取 USD/CNY、HKD/CNY 的最近有效结构化汇率；CNY 固定为 1。
7. 单项缺价沿用最近有效价格并标记 `STALE`；超过 30% 的变动标记
   `PENDING_REVIEW` 并使用上次有效价估值。
8. 将估值输入交给：

```bash
python3 {baseDir}/scripts/daily_job.py build-report --input valuation.json
```

9. 校验变化归因之和等于净资产变化；同一估值日按快照键更新版本，不新增重复
   正式快照。
10. 先写行情快照，再写家庭每日快照，最后将报告投递到配置的管理员私聊。

不得因周末、节假日或基金净值滞后而伪造当天价格；报告必须显示真实数据日期和
`STALE`/`PENDING_REVIEW` 提示。

## 风险边界

本 skill 仅做家庭财务记录、估值和报告，不提供投资建议，不自动交易，不管理
消费流水、税务或贷款摊销计划。
