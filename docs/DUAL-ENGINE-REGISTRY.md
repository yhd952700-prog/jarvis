# 双引擎唯一权威登记（Hughes 2026-12-19 改裁「要带双引擎」）

机器可读登记：`src/common/dual_engine_registry.py`（数据不是存储层）；
治理域登记：`src/common/governance_authority.py`（一域 `dual_engine`，
唯一 authority=`python_gateway`）。守卫：
`tests/governance/test_dual_engine_registry.py` +
`tests/governance/test_authority_registry.py`。
治理接管分片 D（2026-12-19）自 `governance/merge-20261219c` 语义
收编，适配 integration 现行状态；分片 A/B/C/D 已串行合并
落地，B-13/14/17 行为批待办在登记表内如实标注。

sidecar 执行面为 `sidecar/` TS 单宿主（signed loopback IPC 零依赖，
Node 24.24.0 钉版，15 批收敛唯一宿主；治理枝 B-15
`js.syntax_check`/信封/禁状态写契约已收编入 `job.execute`，
不建第二 sidecar 进程，`runtime.agent` 只登记契约、`agent.step` 未接线 fail-closed 如实拒绝）。IPC 契约
唯一权威 `src/dual_engine/`（protocol/supervisor/client），与
`sidecar/src/protocol.ts` 由 parity 测试锁定（359 方法：含 data.retention、job.execute 与 runtime.agent）。
`X-Jarvis-Client: node-sidecar` 为调用方契约（常量单源
`dual_engine_registry.GATEWAY_CLIENT_HEADER/SIDECAR_CLIENT_VALUE`，
api_usage 已 import 单源计数，本地常量已删）。

其余五项裁定不变：196 观察后分批删、云终端不启用、订阅等
Client ID、LGPL 邮箱保留、正式发布门槛。OpenMausBot
`enterprise/` 与 `server/license-*.ts` 禁碰禁移植不变。

## 分工一句话

Python 主引擎 = 控制面 + 全部状态单一真相 + 权限/审批裁定；
Node sidecar 引擎 = 无状态执行面，TS 成熟核心真运行移植。
双引擎不是双权威：每职责单引擎、状态只一份、裁定只一处。

## 14 职责归属（14/14 单引擎）

| # | 职责 | 引擎 | 权威/执行面 | sidecar 边界 |
|---|---|---|---|---|
| 1 | Registry | Python | bots + company_spaces/memberships + roles.py | 只读查询 |
| 2 | Runtime | **Node** | 目标 sidecar agent loop；现状 Python loop 仍在跑、runtime.agent 契约已注册而 agent.step 未接线 | 不持久化会话/记忆/任务 |
| 3 | Orchestrator | Python | 委派登记 + task_ledger 派活 | 只执行已裁定子任务 |
| 4 | Memory | Python | kernel + account/lt（B-11） | RPC 检索/写入 |
| 5 | Session | Python | conversation_store/chat（lifecycle 已落地（分片 C）） | 只读快照带版本 |
| 6 | Task | Python | task_ledger（B-08）+ DB 租约（B-10） | 领取/回报，幂等键 |
| 7 | Workflow | Python | workflow engine + 单调度宿主（taskiq 已删（分片 B）） | 只执行 step 动作 |
| 8 | Model Gateway | Python | model_hub（B-13，去旧链回落为行为批待办） | RPC 回调补全 |
| 9 | Provider | Python | model_hub runtime + vault | 零凭证持有 |
| 10 | Computer | **Node** | sidecar lifecycle/lease/recovery 执行面 | 租约裁定/Space 归属 Python；云终端不启用 |
| 11 | Connector | **Node** | sidecar 唯一执行面；状态权威 connect_apps+vault（B-14 停双写待办） | 单次 scoped grant |
| 12 | Permission | Python | permission_center（B-05）+ memberships（casbin_shadow 已删（分片 B）） | 请求-服从，fail-closed |
| 13 | Approval | Python | 四档 + workflow_approvals（B-06），敏感恒问 | 发起/等待，不自裁 |
| 14 | Event | Python | kernels EventBus（B-16） | RPC ingest 上报 |

计数：Python 11/14，Node sidecar 3/14（Runtime/Computer/Connector
执行面），双归属 0，未归属 0。借模型/纯算法不算第二实现，须在
登记表 `borrow` 写明且不得形成可独立运行的第二份。

### sidecar 候选采用序（逐职责，源码级复核+许可+测试后采用）

- Runtime：① OpenClaw agent-core/embedded-runner（MIT）→
  ② Rakazo runtime/runs（Apache-2.0）→ ③ OpenMausBot
  harness/drivers（Apache-2.0，禁区除外）。Hermes Python 件
  只作 Python 侧辅助，不保留第二 loop；Python 旧 loop 按
  替换序停写-删除，shadow 须登记期限（B-15，langgraph 已由接管分片 B 删除）。
- Computer：① Rakazo computers lifecycle/lease/recovery +
  protected-browser → ② OpenMausBot computer-*/browser →
  ③ Hermes terminal_backends 模型移植入 sidecar。
- Connector：① Paperclip connectors 模型 → ② Rakazo
  integrations/mcp → ③ OpenMausBot connector-*；先行收编
  activepieces piece-http POC 子进程并入 sidecar 后删独立路径。

## 状态单一真相

任务/会话/记忆/审批/权限/登记/模型配置与成本/连接状态/
事件日志与审计/workflow checkpoint/电脑租约，全部 Python
一份（登记表 `STATE_TRUTH` 逐域写明 store）。sidecar：
无数据库、无账本文件、无长期缓存；只许只读缓存（带版本/
TTL，过期即弃、永不回写）与任务级临时 scratch（Space 隔离
路径、TTL 清理）。sidecar 重启不丢真相、不重放副作用
（凭幂等键对账）。状态写方法（task.create 等 9 个）不在
契约内，收到即显式拒绝（`FORBIDDEN_STATE_WRITE_METHODS`
双侧镜像，parity 锁定）。

## 引擎间 RPC 契约（缺一不算接通）

登记表 `RPC_CONTRACT` 逐项，现行实现：signed loopback IPC
（127.0.0.1 临时端口，HMAC+nonce+时间窗）；每启动一次性密钥
经 stdin boot 行下发，密钥不落盘不入日志；Space 信封守卫
已执行（space 作用域 op 与 job.execute 声称 Space 必须带签名
信封且相等，mismatch fail-closed；Python 侧按 memberships
重新解析）；幂等键 task_id+step_id+attempt（job 信封含
idempotency_key）；方法类超时 + deadline 传播；熔断（判定类
fail-closed、执行类降级报错不假成功）；有界在途队列；
protocol_version + Node 版本握手，不匹配拒绝启动；结构化
错误码，审计只写 Python；默认零凭证下发（模型 Python 回调，
连接器单次 scoped grant）。`js.syntax_check` 只编译不执行
（node:vm 唯一登记例外：仅 `sidecar/src/job.ts`，payload
导入图门禁 vm 执行面 API）。

## 防双写重叠守卫

禁双账本（sidecar 禁数据库/ORM 持久依赖）、禁双循环
（调度/心跳/定时只 Python 单宿主）、禁双监听（sidecar 只
loopback RPC，禁第二总线/直推前端）、禁双写（变更经 RPC
写 Python 权威）、禁双裁定（权限/审批只 Python，RPC 不通
fail-closed）、禁双实现（旧实现停写-删除，shadow 登记
期限）、禁影子 Node 路径（新增 Node 子进程执行面先登记）。
代码守卫：parity 测试（方法集/错误码/常量/信封/禁状态写
镜像）、payload 导入图门（零 npm 依赖、逃逸内置、vm 窄
例外）、sidecar 无写面扫描、Node 子进程入口登记核对。

## 存量 TS/Node 面实查（integration 60c31896，分片 D 复核）

console-src 67 个 .ts/.tsx（106 跟踪文件，构建期，dist 正典
不重建；console 退役步1 未落定）、frontend 27 个 .ts/.tsx
（islands 组件/构建层）、JS SDK 15 个、eap 浏览器实验 6 个、
ui2 foundation 内嵌 JS——均非运行时引擎，不并 sidecar。
既有 Node 执行三面登记分界：activepieces POC（唯一登记
例外，Connector 落地时收编）、skill_runtime node 解释器
（用户技能沙箱，不进 sidecar 进程）、MCP node 白名单
（外部 MCP server，非 sidecar）。

## 打包与生命周期

Node 24.24.0 精确钉版 + 官方包哈希校验随包分发（登记单源
`packaging/dual-engine-manifest.json`，pin_surfaces 全登记；
禁浮动版本、禁用户自备 Node 冒充随包）；sidecar 与主程序
单一版本号进 payload manifest；Python 拉起守护、健康探活 +
退避重启、Python 退出必杀 sidecar 禁孤儿；日志收进 Python
日志目录结构化、密钥禁入；随主程序原子升级/整包回滚，禁
新旧双 sidecar 并存；运行时禁联网下载依赖。SBOM：Node
二进制登记 `compliance/DUAL-ENGINE-SBOM.json` 并入根
`docs/compliance/sbom-cyclonedx.json` 与 THIRD-PARTY-NOTICES；
sidecar 零 npm 依赖（无 dependencies 故无 lockfile，manifest
登记 none），禁 postinstall，逐模块许可核（Rakazo NOTICE
链、Paperclip 子许可、OpenMausBot 禁区）。随包集恰为 sidecar
源非测试全集，payload 门逐文件字节比对（job.ts 在内）。

## 落地序（Hughes 2026-12-19「Space 放在后面才弄」）

核心移植优先，Space 隔离层后加；信封 Space 守卫已执行，
隔离路径与跨 Space 统一负测为收尾项。审批/保留边界与状态
单一真相不随 Space 后置而放松。

① 本登记 + 守卫（分片 D 已落地）→ ② sidecar 地基（15 批
已收敛唯一宿主）→ ③ Computer TS 核心（已入 sidecar）→
④ Connector 收编 activepieces（未完成）→ ⑤ Runtime loop
替换（Python 旧 loop 停写-删除，未完成）→ ⑥ Space 层收尾
（隔离路径与跨 Space 统一负测）。每步唯一权威登记→契约→
接入→集成测试→停旧写→清旧代码，状态单一真相全程不破。

## TS Runtime 契约（核心融合第四批分片 D，2026-12-19）

Runtime 只登记契约、未接线：方法 `runtime.agent` / 能力
`agent.step`（359 方法之一），契约面
`sidecar/src/runtime/runtime-contract.ts`（零依赖
`dispatchRuntime` + `RUNTIME_METHOD_SCHEMA`；`protocol.ts` 一
schema、`server.ts` 一 case 注册，收敛 sidecar op 登记形状
`{space_id, op, payload} -> {outcome}`，信封 Space 精确匹配）与
Python 镜像守卫 `src/dual_engine/runtime.py:validate_runtime_job`
（并入既有契约权威，不复活旧契约文件），登记数据
`dual_engine_registry.RUNTIME_CONTRACT`。不建第二
sidecar/第二真相/第二 IPC；旧片 c75ec23c 的 HMAC 信封已被收敛
sidecar 签名 IPC 取代，不复造。Orchestrator 委派真相恒 Python。

负测面（双侧）：无状态写方法、凭证明文拒绝（只许 `vault://`
引用）、审批绕过拒绝（敏感类须非 Bot 审批人）、跨 Space 拒绝、
委派方法拒绝、未接线 `agent.step` fail-closed（503
`runtime_not_wired`）不冒充。

Vendor 触发（不硬塞）：OpenClaw agent-core+llm-core+
normalization-core（MIT，66c4daa，旧片 c75ec23c 已备 164 文件，
不在现行树内）非 sidecar 零依赖形态——typebox 1.4.5、
libphonenumber-js 1.13.17 两 npm 依赖，且 agent-loop 入口缺
`@openclaw/ai` 四符号（Provider 线权威）。vendor 代码与依赖未入
包、未登记 SBOM 组件；触发条件三齐（接缝供给/正式桩定版、依赖
钉版许可入根 SBOM/NOTICES 并接受进包、上游测试 sidecar 环境
全绿）才 vendor 进 `sidecar/src/runtime/` 并接线、删 Python
旧 loop。
