"""B-13/B-14/B-15/B-16/B-17 唯一权威登记（治理接管分片 D，
2026-12-19，自 governance/merge-20261219c 语义收编并适配
integration 现行状态：分片 A/B/C/D 已串行合并落地（2026-12-19），B-13/14/17 行为批待办如实标注，
不把治理枝事实写成 integration 现状）。

登记表是数据不是存储层：不持有数据、不转发读写，避免再造权威。
每域恰好一个 role=authority；其余面必须写保留理由与清除计划，
由 tests/governance/test_authority_b131417.py 守卫。无正式生产
数据口径：旧测试数据不阻挡收敛；凭证/保险库真保护，旧凭证列
删除仍走删除门，本登记不授权删列/删数据。
"""
from __future__ import annotations

AUTHORITY_REGISTRY = {
    "model": {
        "model_hub": {
            "role": "authority",
            "code": "src/model_hub/{service,store,runtime,discovery,oauth}.py",
            "write": "连接模型页 /model-hub/*；员工绑定>全局默认 resolve；写面 space_id 门控（跨 Space 改/删/引用中性 404 零副作用，modelset/backend-20261219）",
            "read": "工作台聊天 provider_for_agent 只走 model_hub（显式 pk/绑定/全局默认）；未配置诚实引导去连接模型，不回落旧配置链（B-13 行为批 api196-closeout/callers-20261220）",
        },
        "ai_model_config": {
            "role": "legacy_readonly",
            "code": "src/ai/model_config.py（基线 235 处引用，2026-12-19 实测）",
            "write": "账号域 catalog 写面已迁 Model Hub /api/v2/model-hub/catalog*（B23 续清 2026-12-21，旧 /v1/models* 路由真删、调用方全迁）；存储仍 ai_model_config",
            "read": "非工作台 legacy 聊天/路由/备份仍读",
            "retain_reason": "console /v1/models 调用方已迁 Hub；presets/auto-pick/custom-preset 与 catalog CRUD/test/discover/onboard/limits/revoke/key-status/local/providers Hub 等价面已建、旧 /v1/models* 路由全删（B13 分片2+B23 续清 2026-12-21，账号域可见性/key_limits 语义保留）；凭证材料唯一存 vault、表内只留 credential_ref（B23 补丁清零分片2）",
            "clear_plan": "196 逐条登记已完（API196-REGISTRY）；旧路由已删；env 兜底已删（只作一次性迁移源）；旧凭证列删除门已落地：api_key_enc 逐行解密->vault->读回校验->全迁完 DROP COLUMN，解不开的行阻断删列且密文保留 needs_reentry（护凭证不删数据）；剩余=ai_model_config 主表（owner_principal/key 语义）与 Hub catalog 合并、旧 console dist（B19 树）；非凭证旁存储已合并：custom vendor presets（JSON overlay→Hub DB custom_vendor_presets 表）与 key_limits（独立 sqlite→Hub DB key_limits 表），旧文件只作一次性迁移源（B5 分片A 2026-12-23）",
        },
        "env_model": {
            "role": "legacy_readonly",
            "code": "src/ai/model_config.py migrate_env_config_to_store（唯一 env 读取面）",
            "write": "无（部署 env 只作一次性迁移源）",
            "read": "迁移时读 AI_PROVIDER_* 入注册表；运行期 get_provider/resolve_provider/status/auth 均不直读 env 凭证（B23 补丁清零分片2 2026-12-21，allow_env_fallback 参数面真删）",
            "retain_reason": "旧部署 env 配置的一次性迁入通道；删记录后 env Key 不复活（迁移标记）",
            "clear_plan": "env 迁移通道保留至旧部署清零后删 migrate_env_config_to_store+env_model_configured；调优 env（TIMEOUT/MAX_TOKENS/base_url）非凭证兜底不在此列",
        },
    },
    "connector": {
        "connect_apps": {
            "role": "authority",
            "code": "src/integrations/connect_apps.py + src/gateway/connect_apps.py（/v1/connect-apps 多账号）",
            "write": "账号/授权/归属唯一写 connection_accounts 等 DB 行",
            "read": "authorize 三级校验后 credential_for_tool",
        },
        "vault": {
            "role": "authority_credential",
            "code": "src/security/secret_store.py",
            "write": "只存凭证材料（connctr/<service>/<account>）；B14 已停双写：归属唯一权威 DB 行（connections/connection_accounts），vault 不再写 ownership sidecar、存量 sidecar 写路径清除、取用不再被 sidecar 否决（patch3 分片2）",
            "read": "connect_apps/connection_center 按 DB 行归属+授权门裁定后读材料",
            "retain_reason": "凭证唯一存储面（真保护），非连接状态权威",
            "clear_plan": "不清除（凭证唯一存储面）；归属双写已停",
        },
        "connection_center": {
            "role": "legacy_readonly",
            "code": "src/integrations/connection_center.py + src/gateway/connection_center.py（/v1/connection-center 单条目）",
            "write": "旧单条目写面保留兼容（界面已全迁账号面，观察窗内保留）；归属只写 DB 行；migrate_legacy_entries 已建（patch-zero s2）：启动自动+POST /v1/connect-apps/migrate-legacy 幂等迁多账号，材料复制校验、visible_bots 迁工具授权、旧条目保留只读投影",
            "read": "内部执行调用方已迁账号面（notion/github/google/slack/状态判定，patch-zero s2）；旧条目读面剩 test_field/self_heal 聚合（ui2/console 已迁账号面）",
            "retain_reason": "存量旧条目与旧 API 调用方未清零（196 门）",
            "clear_plan": "迁移入口与内部调用方迁移已落地（patch-zero s2）；复合凭证 wordpress/slack 账号面等价端点+catalog 目录已落地（B28 核销 docs/B28-ADAPTER-CONTRACT-20261223.md）；前端调用方全量清单+16 路由等价/缺口已登记 docs/B28-FRONTEND-MIGRATION-20261223.md（ui2 11 处+console 10 处），api_usage 观察 gate 已 fail-closed 守卫（损坏/登记不全不读成零）；等价缺口已处置（ownership/visible-bots/revoke-with-provider/test-field/whatsapp 成对账号面端点 2026-12-23）；界面队列已全迁（ui2 11+console 10+产物三面旧字面全零 2026-12-23）；剩余=观察 epoch（2026-12-23T12:54:22Z）后 gate 有效零调用+静态十查+回归+Hughes 批准，/v1/connection-center 16 路由与单条目写面再删",
        },
        "connections_actions": {
            "role": "execution",
            "code": "src/gateway/connections.py（/v1/connections 动作面）",
            "write": "不写连接状态，只执行 gmail/calendar/github 等动作",
            "read": "经 connection_center owner token 读凭证",
            "retain_reason": "动作面非连接权威，与 connect_apps 职责不同",
            "clear_plan": "动作取凭证改走 connect_apps credential_for_tool 后，owner token 路径退役",
        },
    },
    "event": {
        "kernels_event": {
            "role": "authority",
            "code": "src/kernels/event/__init__.py EventBus",
            "write": "执行/告警/avatar/lcore/workflow 引擎发布唯一总线",
            "read": "订阅者 + gateway/events 只读投影",
        },
        "gateway_events": {
            "role": "projection",
            "code": "src/gateway/events.py（/v1/events 内存环 + /history 审计）",
            "write": "无（只读投影，不发布）",
            "read": "前端/运维读近期事件与审计历史",
            "retain_reason": "读面投影非第二总线",
            "clear_plan": "Event 分片新流面落地后本投影改读新核心或退役，条件=Event 分片合并",
        },
        "collaboration_message_bus": {
            "role": "execution",
            "code": "src/ai/collaboration.py MessageBus",
            "write": "agent 间邮箱投递",
            "read": "agent 收件",
            "retain_reason": "邮箱职责与事件广播不同，非重复总线",
            "clear_plan": "不删；新事件一律走 kernels_event，邮箱不扩为广播",
        },
    },
    "employee_identity": {
        "workbench_bots": {
            "role": "authority",
            "code": "src/workbench/store.py bots 表",
            "write": "新建/改名/删除/绑定只写 bots",
            "read": "员工列表/组织图/聊天会话/identity_mapping 对账",
        },
        "employee_store": {
            "role": "legacy_readonly",
            "code": "src/ai/employee_store.py（jarvis_employees.json）",
            "write": "运行态 save/create 暂留（ai_management/employees_ext）",
            "read": "名册/skills/org/模型绑定旧读面",
            "retain_reason": "旧员工运行态（预算/试用/模型）未等价迁入 bots 域",
            "clear_plan": "运行态字段迁 bots/advanced_config 后写面降 409 只读归档；条件=等价替代+对账 conflict 清零",
        },
        "team_members": {
            "role": "legacy_readonly",
            "code": "src/team/store.py team_members 表",
            "write": "gateway/team 成员创建现仍可写（store.create_member 实测）；身份字段降 409 只读为 B-17 行为批待办；dispatcher 按 kind 执行名册 ensure 暂留",
            "read": "小队成员列表/identity_mapping 对账",
            "retain_reason": "dispatcher 子任务派活按 kind 名册执行，bots 无 kind worker 等价面",
            "clear_plan": "派活改按 bots 能力选 worker 后删 ensure 写面并归档表；a2b 导入改写 bots 同批",
        },
    },
    # 双引擎一域定版（Hughes 2026-12-19「要带双引擎」+「Space
    # 放在后面才弄」）：片 B execution_loop 与片 C python_gateway
    # 对齐为同一域 dual_engine，唯一 authority=python_gateway
    # （Python 主引擎+网关同一写权威）；Node sidecar 只执行、
    # 不持有业务状态、不双写。14 职责/状态单一真相明细登记
    # src/common/dual_engine_registry.py（片 E），本域不复造第二份。
    # LangGraph shadow 已删（src/ai/langgraph_* 不在树内），
    # 已由接管分片 B 删除（taskiq/casbin_shadow/langgraph）。
    "dual_engine": {
        "python_gateway": {
            "role": "authority",
            "code": "src/gateway/ + src/workflow/engine.py WorkflowRuntime + src/kernels/execution ExecutionEngine + src/dual_engine/ IPC 契约（protocol/supervisor/client）；api_usage 计数已由接管分片 A 落地",
            "write": "全部业务状态唯一写面：任务/会话/审批状态（task_ledger/workflow store/conversation store）；Space/权限/审批/审计裁定（sidecar 信封 Space 守卫已执行，隔离层统一负测收尾）",
            "read": "工作台/手机/sidecar 经网关 API 与 workflow runtime/task_ledger 读",
        },
        "node_sidecar": {
            "role": "execution",
            "code": "sidecar/src/server.ts（TS 单宿主零依赖，signed loopback IPC，Node 24.24.0 钉版，15 批收敛唯一宿主）；B-15 job 契约收编 job.execute/js.syntax_check（治理分片 D），runtime.agent 契约已注册（30 方法，核心融合第四批分片 D）、agent.step 未接线 fail-closed，无第二 sidecar 进程；随包登记 packaging/dual-engine-manifest.json + compliance/DUAL-ENGINE-SBOM.json",
            "write": "无状态写：不持久化任务/会话/审批、不直写状态库、不双写；job 内存用完即弃，结果经 RPC/网关 API 回写 Python 权威",
            "read": "只收 Python 下发的不可变 job 信封；X-Jarvis-Client: node-sidecar 为调用方契约（常量单源 dual_engine_registry，api_usage 已 import 单源计数）；审批经 approval.validate/face 与 Python 裁定",
            "retain_reason": "Hughes 双引擎裁定：TS 生态 agent-loop/JS 工具执行宿主，与 Python 主引擎职责不重叠；执行引擎非状态权威",
            "clear_plan": "不清除；agent.step 移植（OpenClaw agent-core，许可/NOTICE 流程）触发条件齐备后接入已注册 runtime.agent 契约，未接线能力如实拒绝（见 dual_engine_registry.RUNTIME_CONTRACT）；Node 24.24.0 已钉版，SBOM/notices 已登记（compliance/DUAL-ENGINE-SBOM.json + 根 sbom-cyclonedx）",
        },
        "goal_task_graph": {
            "role": "execution",
            "code": "src/ai/goal_task_graph.py（手写 DAG，SSOT goal/planning/task 行）",
            "write": "目标分解与图执行状态经 task_ledger 落账，不自建第二账本",
            "read": "orchestration/agent_goal/pump_binding 复用 execute_graph",
            "retain_reason": "生产在用分解层，与 workflow 节点调度层职责不同，非重复循环",
            "clear_plan": "不删；新分解能力一律进此层或 Node sidecar agent.step，禁第三套 DAG",
        },
        "agent_runtime": {
            "role": "execution",
            "code": "src/ai/agent_runtime.py（组合 ExecutionEngine/Evaluator/Memory/EventBus）",
            "write": "运行记录经 memory kernel/task_ledger，不自建状态库",
            "read": "gateway ai_management/main 调用",
            "retain_reason": "组合层非第二执行引擎，执行仍归 ExecutionEngine 内核",
            "clear_plan": "不删；与 Node sidecar 分工：Python 组合裁定、sidecar 无状态步骤执行",
        },
        "resident_pump_scheduler": {
            "role": "execution",
            "code": "src/ai/resident_pump.py + src/tasks/local_scheduler.py + src/workflow/scheduler.py（触发面）；taskiq broker 已由接管分片 B 删除，LocalScheduler 单宿主",
            "write": "领取/定时状态落 local_jobs 与 workflow store，执行经既有路径",
            "read": "gateway status/scheduler_status 投影",
            "retain_reason": "驱动/定时层非执行循环本体；LocalScheduler 已是 B-09/B-10 唯一调度权威",
            "clear_plan": "不删；workflow scheduler 只做触发扫描，定时作业一律登记 LocalScheduler；taskiq 已删，本条已复核",
        },
        "pydantic_ai_pilot": {
            "role": "execution",
            "code": "src/ai/pydantic_ai_pilot.py（flag 默认关，可选 extra）",
            "write": "无生产写面；工具审批只验证原语",
            "read": "仅自身测试",
            "retain_reason": "类型化单 Agent 适配试点，非循环权威；与双引擎不重叠（适配层）",
            "clear_plan": "采用则接 Python 主引擎审批漏斗、否则下一治理批删包；期限=双引擎 agent.step 落地评审时一并裁",
        },
        "pipelines_dag": {
            "role": "execution",
            "code": "src/pipelines/（ETL 组件库，零生产引用，orphan 登记）",
            "write": "无生产写面",
            "read": "仅自身测试",
            "retain_reason": "数据管道库非 agent 执行循环；删除归 B-18 死代码批逐项十查，本批不越界",
            "clear_plan": "B-18 批十查后删或登记为数据域组件，条件=B-18 排期",
        },
    },
}
