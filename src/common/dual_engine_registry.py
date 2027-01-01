"""双引擎唯一权威登记（Hughes 2026-12-19 改裁「要带双引擎」；
治理接管分片 D 语义收编，适配 integration 15 批收敛现状）。

制度全文：docs/DUAL-ENGINE-REGISTRY.md；治理台账 B-20。
本模块是数据不是存储层：不持有数据、不转发读写、不启动进程，
避免登记表本身再造权威。sidecar 执行面为 sidecar/ TS 单宿主
（signed loopback IPC 零依赖，15 批收敛唯一宿主；治理枝 B-15
js.syntax_check/信封/禁状态写契约已收编入 job.execute，不建
第二 sidecar 进程），契约 src/dual_engine/（protocol/
supervisor/client）为唯一 IPC 权威；本登记是其守卫依据，
governance_authority dual_engine 域与本表同口径不复造。

双引擎分工一句话：Python 主引擎 = 控制面 + 全部状态单一真相；
Node sidecar 引擎 = 无状态执行面。14 职责逐项单引擎归属，
任何职责不得双引擎各实现一份（禁补丁重叠/双写/双账本/双循环/
双监听）。其余五项裁定不变：196 观察后分批删、云终端不启用、
订阅等 Client ID、LGPL 邮箱保留、正式发布门槛。
"""
from __future__ import annotations

# 网关调用方契约单源（api_usage 已 import 本单源计数，分片 A+D 合并，
# 禁各写一份字面量）：sidecar 经网关 API 调用时必带此头，
# api_usage 据此计 caller_class=sidecar；signed IPC 本身不走网关。
# 本常量为唯一定义处，api_usage 本地常量已删。
GATEWAY_CLIENT_HEADER = "X-Jarvis-Client"
SIDECAR_CLIENT_VALUE = "node-sidecar"
SIDECAR_GATEWAY_HEADERS = {GATEWAY_CLIENT_HEADER: SIDECAR_CLIENT_VALUE}

ENGINES = {
    "python": {
        "role": "主引擎：控制面 + 状态单一真相 + 权限/审批裁定",
        "runtime": "Python（随包，现有打包链）",
        "state": "全部持久状态唯一写面（见 STATE_TRUTH）",
    },
    "node_sidecar": {
        "role": "sidecar 引擎：无状态执行面（TS 上游核心真运行移植）",
        "runtime": "Node 固定版本随包分发（见 PACKAGING_LIFECYCLE）",
        "state": "无持久状态；只许只读缓存与任务级临时 scratch",
    },
}

# 14 职责逐项归属单引擎。engine 恰好一个；借模型/纯算法不算
# 第二实现，须在 borrow 写明且不得形成可独立运行的第二份。
DUTIES = {
    "registry": {
        "engine": "python", "label": "Registry（Agent/Employee/Space 登记）",
        "authority": "workbench bots + company_spaces/memberships + roles.py",
        "borrow": "Paperclip companies/agents 登记模型（适配概念，不直套 Company）",
        "sidecar_may": "经 RPC 只读查询员工/Space 摘要",
        "sidecar_must_not": "建员工/Space 表、缓存后自行裁定归属",
    },
    "runtime": {
        "engine": "node_sidecar", "label": "Runtime（Agent 执行运行时/loop）",
        "authority": "目标：sidecar agent loop 为唯一执行循环；现状：runtime.agent 契约已注册（359 方法之一）、agent.step 未接线 fail-closed 如实拒绝，Python loop 仍在跑，替换序停写删除未完成（见 RUNTIME_CONTRACT）",
        "borrow": "Hermes Python 件只作 Python 侧辅助，不保留第二 loop",
        "candidates": [
            "1 OpenClaw packages/agent-core + embedded-agent-runner（MIT 66c4daa）",
            "2 Rakazo packages/adapters runtime/runs（Apache-2.0 1cf4ae3）",
            "3 OpenMausBot server/harness + drivers（Apache-2.0 a6a2b8b，enterprise/ 与 license-* 禁）",
        ],
        "sidecar_may": "执行单次 run、工具调用编排、流式回传事件",
        "sidecar_must_not": "持久化会话/记忆/任务；自建调度心跳；绕过审批直调敏感工具",
    },
    "orchestrator": {
        "engine": "python", "label": "Orchestrator（多 Agent 编排/委派）",
        "authority": "Python 委派登记 + task_ledger 派活裁定",
        "borrow": "Hermes delegation_registry（Python 直移植）；Paperclip heartbeat 只借节律",
        "sidecar_may": "接收已裁定的子任务执行单并回报结果",
        "sidecar_must_not": "自行拆任务/派活/改委派关系",
    },
    "memory": {
        "engine": "python", "label": "Memory",
        "authority": "kernel 运行记忆 + account/lt 分界（B-11）",
        "borrow": "Hermes memory_provider 接口；OpenClaw memory-host-sdk 只借模型",
        "sidecar_may": "经 RPC 检索/写入（带 Space 上下文，Python 侧 fail-closed 过滤）",
        "sidecar_must_not": "本地向量库/记忆文件、跨 Space 缓存记忆",
    },
    "session": {
        "engine": "python", "label": "Session（Chat Session）",
        "authority": "Python conversation_store/chat 会话账",
        "borrow": "OpenClaw sessions 模型、Hermes session store（借模型/件）",
        "sidecar_may": "run 内持有会话的只读快照（带版本号，过期即弃）",
        "sidecar_must_not": "会话落盘、自行续写/截断历史后回写",
    },
    "task": {
        "engine": "python", "label": "Task",
        "authority": "task_ledger 唯一权威（B-08）+ DB 租约调度宿主（B-10）",
        "borrow": "Paperclip issues/activity 状态模型",
        "sidecar_may": "领取执行单、回报进度/结果（幂等键见 RPC_CONTRACT）",
        "sidecar_must_not": "任务表/队列/定时器；自行重试改状态",
    },
    "workflow": {
        "engine": "python", "label": "Workflow（定义/状态机/checkpoint/Routines 调度）",
        "authority": "src/workflow engine + 单一调度宿主租约",
        "borrow": "Rakazo routines 模型、Hermes cron 模型（调度仍 Python 单宿主）",
        "sidecar_may": "执行 workflow step 的具体动作（经 Runtime/Computer/Connector）",
        "sidecar_must_not": "第二调度循环、cron、checkpoint 落盘",
    },
    "model_gateway": {
        "engine": "python", "label": "Model Gateway（路由/成本/用量）",
        "authority": "model_hub（B-13）",
        "borrow": "OpenClaw packages/ai、Rakazo providers 只借归一模型",
        "sidecar_may": "经 RPC 回调请求模型补全（凭证不出 Python 进程）",
        "sidecar_must_not": "持有 Provider Key、直连模型厂商、自行计费",
    },
    "provider": {
        "engine": "python", "label": "Provider（Provider Runtime/凭证）",
        "authority": "model_hub runtime + vault 凭证唯一存储",
        "borrow": "Hermes provider_registry 直移植；OpenClaw auth-profiles 归一模型",
        "sidecar_may": "无（模型调用一律 Python 回调）",
        "sidecar_must_not": "凭证存储/缓存、OAuth token 持有",
    },
    "computer": {
        "engine": "node_sidecar", "label": "Computer（Computer Runtime/浏览器/终端执行）",
        "authority": "sidecar computer lifecycle/lease/recovery 为唯一执行面；租约裁定与 Space 归属 Python",
        "candidates": [
            "1 Rakazo packages/adapters computers lifecycle/lease/recovery + protected-browser（Apache-2.0 1cf4ae3）",
            "2 OpenMausBot server/computer-* + browser（Apache-2.0 a6a2b8b，enterprise/ 与 license-* 禁）",
            "3 Hermes terminal_backends 模型（MIT f475d8c，终端执行面移植入 sidecar）",
        ],
        "sidecar_may": "浏览器/终端/桌面动作执行、画面帧回传",
        "sidecar_must_not": "云终端启用（裁定不变，待 Hughes）；跨 Space 复用浏览器 profile/cookie",
    },
    "connector": {
        "engine": "node_sidecar", "label": "Connector（Connector Runtime 执行）",
        "authority": "sidecar 为唯一连接器执行面；连接状态/归属权威仍 connect_apps+vault（Python，B-14）",
        "candidates": [
            "1 Paperclip server connectors 模型（MIT 76e93e6，五家最大连接器面）",
            "2 Rakazo adapters integrations + mcp（Apache-2.0 1cf4ae3）",
            "3 OpenMausBot server/connector-*（Apache-2.0 a6a2b8b，enterprise/ 禁）",
            "先行收编：activepieces piece-http POC 子进程并入 sidecar 后删独立子进程路径",
        ],
        "sidecar_may": "以 Python 下发的单次 scoped grant 执行连接器动作",
        "sidecar_must_not": "连接账号表、长期凭证持有、自行刷新 OAuth 并落盘",
    },
    "permission": {
        "engine": "python", "label": "Permission",
        "authority": "permission_center 唯一判定面（B-05）+ memberships 判定；casbin_shadow 已由接管分片 B 删除，casbin_decision 唯一判定",
        "borrow": "OpenClaw tool-policy、OpenMausBot permission broker 只借形态",
        "sidecar_may": "执行前经 RPC 请求判定并服从结果",
        "sidecar_must_not": "本地权限缓存裁定、RPC 不通时放行（fail-closed）",
    },
    "approval": {
        "engine": "python", "label": "Approval",
        "authority": "四档语义 permission_center + workflow_approvals 待决账（B-06）；敏感/保留恒问",
        "borrow": "Paperclip approvals 模型、Hermes approval detection",
        "sidecar_may": "发起审批请求、等待裁定结果后继续/中止",
        "sidecar_must_not": "自建审批账/规则、超时默认通过",
    },
    "event": {
        "engine": "python", "label": "Event",
        "authority": "kernels EventBus 唯一总线（B-16）；gateway/events 只读投影",
        "borrow": "OpenMausBot app-event-catalog 契约形态、Paperclip realtime 传输形态",
        "sidecar_may": "经 RPC ingest 上报执行事件（Python 侧定序/落审计）",
        "sidecar_must_not": "自建事件总线/订阅权威、直推前端绕过 Python 投影",
    },
}

# 状态单一真相：每域恰好一份，owner 恒 python；sidecar 侧
# storage 只能 none/cache_readonly/scratch_ephemeral。
STATE_TRUTH = {
    "task": {"owner": "python", "store": "task_ledger", "sidecar": "none"},
    "session": {"owner": "python", "store": "conversation_store/chat", "sidecar": "cache_readonly"},
    "memory": {"owner": "python", "store": "kernel+account/lt（B-11）", "sidecar": "none"},
    "approval": {"owner": "python", "store": "workflow_approvals+permission_center 档位", "sidecar": "none"},
    "permission": {"owner": "python", "store": "permission_center+memberships（casbin_shadow 已删（分片 B））", "sidecar": "none"},
    "registry": {"owner": "python", "store": "bots+company_spaces/memberships", "sidecar": "cache_readonly"},
    "model_config_cost": {"owner": "python", "store": "model_hub", "sidecar": "none"},
    "connector_state": {"owner": "python", "store": "connect_apps+vault", "sidecar": "none"},
    "event_log_audit": {"owner": "python", "store": "kernels EventBus+审计账", "sidecar": "none"},
    "workflow_checkpoint": {"owner": "python", "store": "src/workflow store/checkpoint", "sidecar": "none"},
    "computer_lease": {"owner": "python", "store": "DB 租约（fencing，B-10 形态）", "sidecar": "scratch_ephemeral"},
    "run_scratch": {"owner": "python", "store": "任务级临时目录（Space 隔离路径，TTL 清理）", "sidecar": "scratch_ephemeral"},
}

# 引擎间 RPC 契约（实现片须逐项落地，缺一不算接通）。
RPC_CONTRACT = {
    "transport": "signed loopback IPC（127.0.0.1 临时端口，HMAC+nonce+时间窗，src/dual_engine/ 唯一宿主契约）；禁公网监听、禁局域网暴露、禁第二 Node 执行进程",
    "auth": "每启动一次性共享密钥（Python 生成、经 stdin boot 行下发、env 净化），请求/响应 HMAC 签名+nonce 防重放，无密钥/错密钥 fail-closed，密钥不落盘不入日志；经网关 HTTP 调用带 X-Jarvis-Client: node-sidecar（GATEWAY_CLIENT_HEADER 单源，api_usage 已 import 单源计数）",
    "space_context": "SpaceContext 信封字段 space_id 已执行守卫：space 作用域 op 与 job.execute 声称 Space 必须带签名信封且相等，mismatch fail-closed（integration 现行）；Python 侧按 memberships 重新解析，sidecar 声明不作数。隔离层统一负测为收尾项（Hughes「Space 放在后面才弄」指隔离层后加，不放松信封守卫）",
    "idempotency": "每执行单带幂等键 task_id+step_id+attempt；Python 账本去重，重复回报返回首次结果；sidecar 重启后凭幂等键对账，不重放副作用",
    "timeout_deadline": "每方法类登记超时（判定类短、执行类长），deadline 随调用传播；超时=未知结果，凭幂等键查询裁定，禁盲目重试副作用",
    "circuit_breaker": "连续失败熔断：permission/approval/model 类 fail-closed 拒绝；computer/connector 类降级报错不假成功；半开探测恢复，熔断状态入审计",
    "backpressure": "在途执行单有界队列，满则 Python 侧排队/拒绝，不在 sidecar 无界堆积",
    "version_handshake": "启动握手 protocol_version+sidecar build hash+Node 版本；不匹配拒绝启动并报错，不带病运行",
    "errors_audit": "结构化错误码（denied/timeout/breaker_open/version_mismatch/internal）；审计只写 Python 账，sidecar 日志不作审计真相",
    "credentials": "默认零凭证下发：模型调用 Python 回调；连接器单次 scoped grant（短 TTL、单动作、不可落盘）；禁长期 Key/token 进 sidecar",
}

# 防双写重叠守卫（制度层；代码守卫见 tests/governance/
# test_dual_engine_registry.py，依赖/文件扫描随实现片扩）。
ANTI_OVERLAP_GUARDS = [
    "禁双账本：sidecar 禁引入数据库/ORM 持久依赖（sqlite/prisma/drizzle 等），禁自建表/账本文件",
    "禁双循环：调度/心跳/定时只 Python 单宿主（DB 租约 fencing）；sidecar 只许健康探活响应",
    "禁双监听：sidecar 只监听 loopback RPC；禁第二事件总线/订阅权威/直推前端",
    "禁双写：一切状态变更经 RPC 写 Python 权威；sidecar 缓存只读带版本，永不回写",
    "禁双裁定：权限/审批/保留边界只 Python 裁定；sidecar 请求-服从，RPC 不通 fail-closed",
    "禁双实现：14 职责每项单引擎；旧实现按替换序停写-删除，不长期双跑（shadow 须登记期限）",
    "禁影子 Node 路径：新增 Node 子进程执行面须先登记本表；存量三面见 EXISTING_NODE_SURFACES",
]

# 存量 Node/TS 面实查（integration 60c31896，2026-12-19 分片 D 复核）。
EXISTING_NODE_SURFACES = {
    "console_src": {
        "evidence": "旧驾驶舱源码树 67 个 .ts/.tsx（106 跟踪文件），React 18，package.json private；console 退役步1 未落定（旧 dist 69 文件仍跟踪）",
        "disposition": "构建期 TS，非运行时引擎；console dist 正典不重建口径不变，不并入 sidecar",
    },
    "frontend_lib": {
        "evidence": "frontend/ 27 个 .ts/.tsx（32 跟踪文件），islands 组件/构建层",
        "disposition": "构建期组件层；React 组件层正规构建分批，不作 sidecar 职责",
    },
    "js_sdk": {
        "evidence": "sdk/javascript/jarvis-sdk 15 个 .ts，axios 客户端",
        "disposition": "对外客户端 SDK，非引擎；不随 sidecar 分发",
    },
    "eap_browser": {
        "evidence": "eap/01-browser-click-through 6 个 .ts + package.json",
        "disposition": "实验面；Computer 职责落地时按十查处置，不成第二浏览器执行面",
    },
    "activepieces_poc": {
        "evidence": "src/integrations/activepieces/runtime/{package.json,package-lock.json,runner.cjs}，@activepieces/piece-http 0.13.8 锁版，flag 默认关，SpaceContext 重解析+env 净化+审计走连接器权威",
        "disposition": "B15 扩面（patch3 分片2）：piece-http 真执行已接生产入口 POST /v1/connect-apps/activepieces/execute（connect_apps 单通道授权/审批/审计，loopback-only，无凭证）；补丁清零分片2（2026-12-21）：runtime npm ci 实装后 piece 实跑测试全过（26 passed，含真子进程执行/审批消费/负测，不再跳过）、api-client 已重生含 execute（1035 ops）；仍为唯一登记 Node 子进程例外，Connector 并入 sidecar 后删独立子进程路径；剩余=正式包随包暂存 node_modules（stage_payload 必备四处同步，触发=打包批）未装时 status/runtime_missing 诚实触发不冒充；扩更多 piece 条件=MIT core 件+版本锁/SBOM/NOTICE+connect_apps  scoped grant+egress 裁定，enterprise/ee 禁碰，不建第二 Workflow 引擎（工作流权威 src/workflow）",
    },
    "skill_runtime_node": {
        "evidence": "src/gateway/skill_runtime.py INTERPRETERS 含 node（用户技能解释器）",
        "disposition": "用户技能沙箱执行，非引擎职责；与 sidecar 分界：技能代码不进 sidecar 进程，权限/审批仍 Python 裁定",
    },
    "mcp_node_allowlist": {
        "evidence": "src/adapters/mcp/mcp_adapter.py 命令白名单含 node/npx（外部 MCP server 启动）",
        "disposition": "外部 MCP server 进程，非 sidecar；连接状态权威仍 connect_apps",
    },
    "ts_sidecar": {
        "evidence": "sidecar/src/server.ts（TS 单宿主，signed loopback IPC，Node 24.24.0 钉版随包，359 方法契约 parity 锁定(usage.value+checkpoint.value+remote.value+circuit.value+cost.value+budget.value+voice.value+speech.value+price.value+callback.value+warning.value+delivery.value+rate.value+timbre.value+pitch.value+volume.value+bool.value+count.value+size.value+duration.value+ratio.value+money.amount+list.pagination+security.expiry+pool.bounds+error.detail+security.acl+security.totp+tech.api_debug+tech.db_guard+money.time+space.legacy_claim+security.upload_scan+calendar.store+office.esign+life.household+life.shopping+email.rules+opinion.monitor+contract.review+support.draft+voice.simultaneous+social.queue+agent.cli+memory.cli+backup.path_rewrite+skill.binding+rss.subscription+correction.rules+health.remind+supplier.compare+intel.report+model.registry+ai.distill_retrieval+reasoning.chain_of_thought+reasoning.deductive+media.image_format+desktop.firewall+desktop.about+music.metadata+music.midi+ops.ingest_job+ops.event_json_safe+ops.signal_coalesce+ops.kernels_registry_lookup+ops.kernels_init_shutdown+ops.kernels_transition+ops.kernels_drive_all+ops.kernels_snapshot+ops.kernels_lifecycle+ops.alerts_list+ops.owner_summary+data.competitor_watch+office.invoice_fields+intel.recommend_intent+intel.evaluate_plan+security.phishing+context.budget+intel.decision+life.trips+cost_routing.grade+avatar_id.validate+desktop.no_window_flags+listeners.remove+alerts.sinks+gateway.stop_log+window.icon+tray.icons+upgrade.version+html.text+link.header+web.extract+center.status+iso.time+artifacts.cli+search.tokens+intel.correction+build.info+dependency.probe+sqlite.no_mmap+process.pid_probe+system.metrics+hooks.dead_letter+stats.percentile+batch.chunked+window.sliding+archive.dated+text.decode+life.care+voice.turns+office.business_card+survey.analysis+feature.flags+text.table+upload.resumable+media.image_batch+intel.graph_summary+data.market_intel+skill.library+activity.rows+computer.status+connections.status+team.reconcile+adapter.catalog+collab.edit+edge.readiness+topo.sort+data.report+data.anomaly+life.study+office.doc_comments+office.meeting+office.scheduling+causal.world+dr.readiness+semver.judgement+disk.full+capacity.budget+canary.gate+multipart.form+date.shape+pkce.verifier+csv.guard+byte.format+builtin.wrapper+deep_research.tool+plugin.tool+media.tool+research.tool+code.runner+file.tool+memory.tool+knowledge.filetype+datetime.tool+name.clean+skill.frontmatter+brand.judgement+session.lifecycle+voice.vad+voice.stt+voice.tts+voice.audio_decode+voice.diarization+ocr.judgement+voice.translate+task.priority+reminder.settings+scheduler.daily_run+scheduler.interval_chain+scheduler.tick_trigger+cost.anomaly_job+intel.weekly+system.jobs+intel.budget+barcode.decode+llm.json+pdf.render+media.video+media.image+shell.cli+github.digest+suggest.c+cost.metering+chaos.drill+brief.daily+briefing.morning+code.graph+evaluation.llm_eval+radar.ingest+plan.steps+reminders.cli+solution.cli+org.cli+cost.cli+research.deep+content.patrol+markdown.structure+upgrade.file_manifest+knowledge.chunk+skill.draft_review+skill.record+skill.dependency+org.template+seo.structure+org.snapshot+scenario.validation+registry.fields+office.layout+routine.config+rebuttal.judgement+perception.judgement+difficulty.classify+model.failure+file.classify+upstream.error+team.summary+employees.quality+connectapps.summary+projects.summary+meetings.link+plugins.list+owner.entries+chat.nav+offline.status+mcp.presets+documents.limits+ledger.judgement+inbox.triage+contract.expiry+log.cluster+teach.draft+death.diagnosis+memory.sleep+evaluation.aggregate+metrics.usage_spend+metrics.task_dimensions+metrics.anomaly_thresholds+metrics.scenario_defaults+forecast.presentation+usage.report+economy.billing+skill.manifest+skill.usage+orchestration.aggregate+assignment.select+utf16.slice+briefing.speech+notify.shorten+export.safe_name+voice.subtitle_segments+selfmod.evidence+upgrade.console_contract+upgrade.separation+model.discovery+golden.regression+working.memory+decision.twin+data.retention+job.execute+runtime.agent+review.debate+license.assessment+version.change+intel.proposal+probation.gate+intel.capability+vendor.preset+forecast.series+stats.descriptive+artifacts.report+rate.judgement+evaluation.metrics+evaluation.agreement+ops.token_report+evaluation.report+fleet.status+radar.assessment+cost.anomaly+sizing.estimate+l10k.benchmark+planner.contract+key.limit+governance.dispatch+automation.gate+resource.steward+retention.policy+retention.planning+avatar.presentation+update.channel+update.policy+release.record+compat.matrix+support.ticket+plugin.migration+twa.status+voice.settings+goal.notify+push.ledger+ops.backend_d+ops.overview+ops.daily_summary+ops.balance_alerts+search.fusion+evidence.chain+dashboard.analytics+usage.grouping+ops.drilldown+ops.activity+ops.guard+ops.fleet+rss.status+connectivity.status+reasoning.params+model.pick+routing.quality+verification.verdict+roster.payload+local.model+status.render+health.judgement+benchmark.judgement+layout.ratios+knowledge.gate+verification.checklist+delegation.registry+golden.gate+alert.rule+deletion.proof+breach.window+selfupgrade.state+backup.retention）；B-15 js.syntax_check/信封/禁状态写已收编 job.execute，无第二 sidecar，runtime.agent 只登记契约、agent.step 未接线 fail-closed 如实拒绝（见 RUNTIME_CONTRACT））",
        "disposition": "双引擎 Node 执行面唯一本体（Runtime/Computer/Connector 落点），非影子路径；agent.step 移植接入同一契约",
    },
    "hyperframes_validator": {
        "evidence": "src/common/hyperframes_status.py 以 node 子进程跑 @hyperframes/parsers 0.10.83 validateCompositionHtml（Hughes 2026-12-30 热门接入，Apache-2.0），HTML 经 stdin，未装诚实报 unavailable",
        "disposition": "无状态校验子进程，非引擎职责；不渲染/不启浏览器/不联网，状态权威仍 Python；随包 node_modules 暂存未装时诚实不可用，不冒充已校验",
    },
    "echarts_render": {
        "evidence": "src/ai/tools/oss_tools.py 以 node 子进程跑 frontend/scripts/echarts-render.mjs（Apache ECharts 6.1.0 SSR SVG，face6 整包接入），payload 经 stdin，未装诚实报 unavailable",
        "disposition": "无状态渲染子进程，非引擎职责；不启浏览器/不联网，图表数据权威仍 Python；node 或脚本未就绪时诚实不可用，不冒充已渲染",
    },
    "ui2_foundation": {
        "evidence": "ui2-clean/foundation.inline.js（五家前端纯函数移植落点）",
        "disposition": "前端内嵌 JS，非 Node 运行时；外观/形态锁定不变",
    },
}

PACKAGING_LIFECYCLE = {
    "node_pin": "Node 24.24.0 精确钉版+官方包哈希校验（packaging/dual-engine-manifest.json 单源，pin_surfaces 全登记）；禁浮动版本、禁用户自备 Node 兜底冒充随包",
    "bundle": "sidecar 代码+生产依赖随安装包分发，进 payload manifest 与 build_info 登记；与主程序单一版本号，禁单独漂移升级",
    "supervision": "Python 主引擎拉起/守护（登记 startup_manifest）；健康探活+退避重启；Python 退出必杀 sidecar（进程组/Job Object，禁孤儿进程）",
    "logs": "sidecar stdout/stderr 收进 Python 日志目录结构化落盘，带 space/task 关联 id；密钥/凭证禁入日志",
    "upgrade_rollback": "随主程序原子升级；握手版本不匹配拒绝启动；回滚=整包回滚，不留新旧双 sidecar 并存",
    "sbom": "Node 二进制登记 compliance/DUAL-ENGINE-SBOM.json 并入根 docs/compliance/sbom-cyclonedx.json 与 THIRD-PARTY-NOTICES；sidecar 零 npm 依赖（package.json 无 dependencies，故无 lockfile，manifest npm_dependencies 登记 none）；禁 postinstall 脚本；逐模块许可核（OpenMausBot enterprise/ 与 license-* 禁、Rakazo NOTICE 链、Paperclip 子许可）",
    "offline": "运行时禁联网下载依赖/模型；缺失即诚实报错，不假装可用",
}

# 落地顺序（Hughes 2026-12-19「Space 放在后面才弄」）：核心
# 移植优先，Space 隔离层后加。RPC 契约预留 Space 上下文字段
# 占位，不阻塞核心登记/移植；审批/保留边界与状态单一真相
# 不随 Space 后置而放松。
SEQUENCING = [
    "1 本登记+守卫（分片 D 已落地）",
    "2 sidecar 地基（进程守护/RPC 契约/握手/健康，15 批已收敛唯一宿主）",
    "3 核心移植：Computer TS 核心（lifecycle/lease/recovery 已入 sidecar）",
    "4 核心移植：Connector 收编 activepieces（piece-http 已接生产执行入口 patch3 分片2；并入 sidecar 删独立子进程未完成，仍为登记例外）",
    "5 核心移植：Runtime loop 替换（Python 旧 loop 停写-删除，未完成）",
    "6 Space 层收尾：SpaceContext 信封守卫已执行，隔离路径与跨 Space 统一负测收尾",
]


# TS Runtime 契约登记（核心融合第四批分片 D，2026-12-19 语义收编入
# integration）：只登记契约、未接线。执行面落点为唯一收敛 sidecar
# （sidecar/src/runtime/，METHOD_SCHEMAS op 登记形状
# {space_id, op, payload}->{outcome}，信封 Space 精确匹配）；Python
# 镜像守卫并入既有契约权威 src/dual_engine/runtime.py。不建第二
# sidecar/第二真相/第二 IPC。Orchestrator 委派真相恒 Python
# （DUTIES.orchestrator）。
RUNTIME_CONTRACT = {
    "method": "runtime.agent",
    "capability": "agent.step",
    "wired": False,
    "contract_faces": [
        "sidecar/src/runtime/runtime-contract.ts（dispatchRuntime + RUNTIME_METHOD_SCHEMA，零依赖；protocol.ts 一 schema + server.ts 一 case 注册）",
        "src/dual_engine/runtime.py validate_runtime_job（双侧镜像守卫，既有契约权威内）",
    ],
    "guards": [
        "无状态写方法：state/task/session/approval/memory/run 写 op 契约层拒绝",
        "凭证明文拒绝：嵌套明文密钥字段拒绝，只许 vault:// 引用，零凭证持有",
        "审批绕过拒绝：auto_approve/skip_approval 等旗标拒绝；敏感类（对外发送/发布/花费/合同/付款/凭证使用）须非 Bot 审批人先行裁定",
        "跨 Space 拒绝：信封 Space 与 params/payload/run Space 精确匹配，委派目标跨 Space 拒绝",
        "未接线 fail-closed：agent.step 只登记契约，执行如实拒绝（503 runtime_not_wired）不冒充",
        "委派拒绝：orchestrator.delegate/task.dispatch 等不在契约内，委派真相留 Python",
    ],
    "vendor": {
        "upstream": "openclaw/openclaw packages/agent-core+llm-core+normalization-core",
        "upstream_commit": "66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b",
        "license": "MIT",
        "prepared_in": "corefusion4 分片 D c75ec23c（164 文件 verbatim vendor）；tier1-b 2026-12-22 分支 fix/tier1b-openclaw-runtime-20261222 落入 src/integrations/openclaw/ts_runtime/ 并补 @openclaw/ai 四符号接缝真移植（vendor/openclaw/ai，小闭包逐字非桩，smoke 含 agent-loop 入口绿），未接线未默认开",
        "sbom_status": "vendor 片 A 2026-12-23：两依赖（typebox 1.4.5 MIT/libphonenumber-js 1.13.17 MIT+Apache 元数据）源码闭包已 vendor 于 ts_runtime/vendor/deps 随 app 树随包（不随包 node_modules，相对导入，裸说明符清零），登记 manifest vendored_dependencies + DUAL SBOM/根 SBOM + NOTICES 第8节，payload 门钉树计数/哈希；未入 sidecar payload（consumer 未接线，塞入即死代码破零依赖/可达门），agent-core 进 sidecar 时同集迁移",
        "zero_dependency": False,
        "trigger": (
            "vendor 非 sidecar 零依赖形态（约 20MB 含上游测试 + typebox 1.4.5/"
            "libphonenumber-js 1.13.17 两 npm 依赖 + agent-loop 入口缺 "
            "@openclaw/ai 四符号 prepareSystemPrompt/"
            "providerToolResultObserver/isResponsesOutputLimitToolCallError/"
            "createEmptyTransportUsage，Provider 线权威），不硬塞。触发条件："
            "@openclaw/ai 接缝由 Provider 权威供给或正式 fail-closed 桩定版 + "
            "两依赖钉版许可入根 SBOM/NOTICES 并接受进 sidecar 包 + 上游测试"
            "在 sidecar 环境全绿，三者齐才 vendor 进 sidecar/src/runtime/ "
            "并接线、删 Python 旧 loop。tier1-b 实测：接缝已供给、钉版许可已登记、上游 vitest 可跑子集 48/56 文件 883 测过（1 仓布局测败、8 套件需网关/provider/run-node-script 未 vendor）；接线另卡宿主面——agent-core 须注入带凭证 streamSimple/completeSimple 与工具 execute，现行契约 sidecar 零凭证持有只许 vault://，2026-12-23 裁定 (a) Python 反向回调 IPC 已实施合并（host-callback/host_callback 负测绿）、vendor 片 A 两依赖源码随包登记齐；剩余验收：8 上游套件（网关/provider/run-node-script 未 vendor）、真 provider 流、Windows 真机、钉版 Node 24.24.0，验收前 agent.step 503、Python 旧 loop 不删"
        ),
    },
}
