# 股东会议案表决应用（虚构演示）

> **免责声明**：本系统中的公司、股东、代理人、名册份额、议案与章程规则全部为随题虚构，
> 仅用于演示会议表决协议与软件实现，**不用于推断任何真实公司的法律结论**。

技术栈：**React 18 + TypeScript + Vite**（前端四端）、**FastAPI + SQLAlchemy 2**（后端）、
**PostgreSQL 18**（持久化），Docker Compose 一键启动。

---

## 1. 业务规则与协议设计

### 1.1 权利表达

| 概念 | 规则 |
| --- | --- |
| 登记名册 `register_entries` | 按登记日固定有权份额与类别；登记日后交易**不改变本次额度** |
| 议案 `proposals` | 各自给出有权类别、通过标准（虚构：**赞成严格超过参与有权票一半**）、截止时间 |
| 回避 `recusal_entries` | 按份额回避，带版本号；回避份额**不计分母**，调整时留版本日志 |
| 出席 `attendances` | 秘书核准；**未出席份额不伪作弃权、不进分母** |
| 委托 `delegations` | 按议案、按份额的**部分委托**（如 A 委托 P 投 60、本人保留 40）；委托不是增发票权；不同议案授权不可拼接；**不允许转委托**；须股东本人确认后生效 |
| 凭据 `vote_credentials` | 可选的预签份额投票凭据，HMAC 令牌、一据一票；撤回委托时自动作废 |
| 选票 `ballots` | 凭据票/在线票统一落表；旧票不删除，标记 `withdrawn`/`late_rejected` |
| 账本 `vote_ledger` | 按（议案, 投票人, 归属股东）记录当前有效占用，唯一约束兜底 |
| 计票版本 `tally_versions` | 每次有效集合变化/封存生成不可改写快照 |
| 复核 `review_cases` | 截止后只能提复核与答复，**不能回写原封存** |

### 1.2 两条投票协议（共用同一账本，互为防双花兜底）

- **预签凭据路**：股东预先把可用份额签成持票凭据（本人持票或代理持票），投票时范围直观；
  委托撤回/凭据作废时旧票退出有效集合，需要重发凭据、重投。
- **在线核验路**：不预发凭据，每次投票实时核验当前有效委托、回避、出席与账本已投份额。

两路都满足：**本人与代理不可能重复投同一份额**。实现上所有写操作先对议案行
`SELECT ... FOR UPDATE` 加锁串行化，再由 `vote_ledger` 唯一约束与剩余额度计算双重兜底。

### 1.3 题面样例（R1）

A 名册 100，委托 P 投 60 并确认；P 在线赞成 60、A 本人反对 40、B 本人赞成 40：

- 当前有效总票 = 60 + 40 + 40 = **140**（参与有权票），赞成 = **100**
- 100 × 2 = 200 > 140，按虚构规则**通过**
- A 的名册 100 与代理 60 **不会加成 160**：账本中 A 的份额只被 P 占用 60、A 占用 40

弃权计入参与分母；回避份额不计；未出席不伪作弃权。

---

## 2. 测试账号（口令统一 `demo123`）

| 账号 | 角色 | 虚构身份与份额 |
| --- | --- | --- |
| `SEC` | 秘书 | 闻岚：核准出席、维护回避名单、调整演示截止、封存、审计汇总（**无改票接口**） |
| `AUD` | 计票复核 | 纪明：只读核验账本/版本链、答复复核案件 |
| `A` | 股东 | 甲安，ordinary 100 份 |
| `B` | 股东 | 乙方，ordinary 40 份 |
| `C` | 股东 | 丙辰，ordinary 80 份（R2 初始回避 30 份） |
| `D` | 股东 | 丁达，preferred 50 份（仅 R4 有权） |
| `E` | 股东 | 戊和，ordinary 30 份 |
| `P` / `Q` | 代理 | 彭璞 / 邱琴，只能在确认委托内代投 |

---

## 3. 一键启动（Docker Compose）

```bash
cd /workspace/105
docker compose up --build
```

- 前端（秘书/股东/代理/复核四端）：http://localhost:8080
- 后端 API：http://localhost:8000
- PostgreSQL：localhost:5432（库 `vote_demo`，用户/密码 `ccdev/ccdev`）
- 后端启动时自动建表并写入虚构种子数据；`db` 首次初始化时另建测试库 `vote_test`

容器内一键跑后端场景测试：

```bash
docker compose run --rm tests
```

> 当前隔离工作区未安装 Docker 守护进程，Dockerfile/Compose 已按上述配置编写并通过 YAML
> 静态校验；实际 `docker compose up --build` 请在装有 Docker 的环境执行。本工作区内的验证
> 采用下方“本地开发”方式真实运行。

---

## 4. 本地开发与验证（本工作区实际执行方式）

前置：容器自带 PostgreSQL（127.0.0.1:5432，`ccdev/ccdev`）、Python 3.12、Node 22。

### 4.1 后端

```bash
cd backend
/opt/python-3.12/bin/python3 -m venv .venv
. .venv/bin/activate
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 准备业务库与测试库
PGPASSWORD=ccdev /opt/postgresql-18/bin/psql -h 127.0.0.1 -U ccdev -d ccdev \
  -c "CREATE DATABASE vote_demo;"   # 已存在可忽略
PGPASSWORD=ccdev /opt/postgresql-18/bin/psql -h 127.0.0.1 -U ccdev -d ccdev \
  -c "CREATE DATABASE vote_test;"

DATABASE_URL="postgresql+psycopg://ccdev:ccdev@127.0.0.1:5432/vote_demo" \
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 4.2 前端

```bash
cd frontend
/opt/node-22/bin/npm install --registry=https://registry.npmmirror.com \
  --cache ./.npm-cache --no-audit --no-fund
/opt/node-22/bin/npm run dev      # http://localhost:5173 ，/api 代理到 8000
/opt/node-22/bin/npm run build    # TypeScript 类型检查 + 生产构建
```

### 4.3 一键验证脚本

```bash
bash scripts/verify.sh   # 重建 vote_test → pytest 全量场景 → 前端 tsc+vite build
```

---

## 5. 本题验证方式与已执行的验证结论

以下结论均为**本工作区内实际执行过**的验证（2026-11-27）：

### 5.1 后端 pytest：14 个用例全部通过（`python -m pytest tests -q` → 14 passed）

| 要求的核对点 | 对应用例 | 实际验证内容 |
| --- | --- | --- |
| 重叠委托超过 100 | `test_overlapping_delegation_rejected` | A 委托 P 60 后再委托 Q 50 被拒（`DELEGATION_EXCEEDS_AVAILABLE`）；P 投 61、A 投 41 均被拒，拒绝事件留痕 |
| P 已投后 A 撤回并重投 | `test_revoke_withdraws_ballot_and_allows_revote` | P 的 60 票标记 `withdrawn` 退出有效集合、账本释放、计票版本按 `delegation_revoked` 递增；P 再投被拒（`NO_CONFIRMED_DELEGATION`）；A 额度恢复后重投 100 |
| 本人两端同时投 | `test_concurrent_self_votes_no_double_spend` / `..._self_and_proxy...` | 双线程同发 60 份：议案行锁串行，先到占 60，后到因剩余仅 40 被拒；账本合计严格 60，无 120 |
| 回避名单变化 | `test_recusal_change_rebalances_ballots` | R2 对 C 回避 30→70，有效份额收缩到 10，原 50 票自动 `withdrawn` 并通知；C 投 11 被拒、投 10 成功；移除回避后额度恢复；版本日志可审计 |
| 截止瞬间旧票晚到 | `test_late_vote_rejected_and_sealed` | 秘书调截止到过去 → 晚到票 409 `LATE_AFTER_DEADLINE`，落 `late_rejected` 不进有效集合；议案自动封存；之后委托/回避调整全被拒，只能提复核，复核答复后封存版本不变 |
| 140/100 样例 | `test_textbook_sample_140_participating_100_for_passes` | 参与 140、赞成 100、反对 40，`passed=true`；账本中 A 被占用合计恰为 100 |
| 严格过半与弃权口径 | `test_half_is_not_passing_strict_rule` | 100/200 不通过；弃权 20 进分母；E 未投的 10 份不伪作弃权 |
| 凭据路全生命周期 | `test_credential_path_full_lifecycle` | 签发/超发拒签/持票人不匹配/一据一票/撤回后凭据作废旧票退出/重发重投 |
| 两路防同一份额双花 | `test_online_and_credential_cannot_double_spend_same_shares` | 在线投过的份额再签凭据被拒（`CREDENTIAL_EXCEEDS_*`） |
| 跨议案/转委托限制 | `test_no_cross_proposal_or_transfer_delegation` | R1 委托不能用于 R3；代理角色调股东接口 403 |
| 类别与出席 | `test_class_eligibility_and_attendance` | ordinary 投 R4 被拒（`CLASS_NOT_ELIGIBLE`）；未出席投票 403 且不计分母（R3 分母 140、未出席 110） |
| 个人仅见自己 | `test_privacy_boundaries` | B 看不到 A 的委托/票/份额视图；秘书看不到凭据令牌；秘书有审计只读接口、无任何改票接口 |
| 未确认委托不可用 | `test_pending_delegation_cannot_be_used` | pending 委托下代理代投 403，但份额已预留，重叠签发仍被拒 |

### 5.2 前端构建与联调

- `npm run build`：TypeScript 严格模式编译 + Vite 生产构建**通过**（39 模块，无类型错误）。
- 真实启动 uvicorn(8000) 与 Vite(5173) 后，经 Vite 代理执行端到端脚本：
  登录九账号 → 140/100 样例通过 → 重叠委托 400 拒收 → 权限隔离 403 → 凭据弃权受理 →
  账本 A 合计 100 → R2 回避调整后有效票归零 → R3 调截止后晚到票 409 留痕、
  `late_rejected` 可查、封存版本链 `online_vote → sealed`、复核答复后封存版本不变。
- 四端界面：秘书台（名册/出席/回避版本/截止/封存/版本链/审计账本/拒绝留痕）、
  股东端（份额视图/委托/凭据/双路投票/撤回重投/复核/办理说明）、
  代理端（有效委托/在线代投/凭据代投/作废通知）、计票复核端（只读核验/复核答复）。

### 5.3 尚未在本工作区执行的验证

- `docker compose up --build`：本环境无 Docker 守护进程，未实际构建镜像；
  Dockerfile、nginx.conf、compose 与初始化脚本仅完成静态编写与 YAML 校验。

---

## 6. 目录结构

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 入口、建表与种子初始化
│   │   ├── models.py          # 全部持久化模型与枚举
│   │   ├── schemas.py         # Pydantic 请求/响应模式
│   │   ├── services.py        # 双路投票协议、行锁、撤回重平衡、封存、复核
│   │   ├── security.py        # 演示 HMAC 登录令牌
│   │   ├── seed.py            # 虚构身份/名册/议案/回避/出席种子
│   │   └── routers/           # auth / meeting / delegations / votes / reviews / comms
│   ├── tests/                 # 14 个 pytest 场景用例
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── views/             # Login / Shareholder / Proxy / Secretary / Auditor
│   │   ├── api.ts  types.ts  auth.tsx  components.tsx
│   ├── Dockerfile  nginx.conf
├── docker/init-test-db.sh     # Compose 首次启动自动建 vote_test
├── scripts/verify.sh          # 本地一键验证
└── docker-compose.yml
```

## 7. 主要拒绝原因代码（界面“被拒留痕”可见）

`CLASS_NOT_ELIGIBLE`（类别无权）、`NOT_ATTENDING`（未出席）、`FULLY_RECUSAL`（全部回避）、
`DELEGATION_EXCEEDS_AVAILABLE`（委托重叠超份额）、`DUPLICATE_DELEGATION`、
`NO_CONFIRMED_DELEGATION`（无有效委托/跨议案）、`INSUFFICIENT_AVAILABLE`（剩余份额不足，防双花）、
`CREDENTIAL_EXCEEDS_SELF/DELEGATION`（凭据超发）、`CREDENTIAL_VOIDED/ALREADY_USED/HOLDER_MISMATCH`、
`LATE_AFTER_DEADLINE`（截止晚到）、`PROPOSAL_NOT_OPEN`（封存后写操作）、
`REVIEW_ONLY_AFTER_SEAL`、`SEAL_NOT_DUE`、`NOT_YOURS`（越权访问他人数据）。
