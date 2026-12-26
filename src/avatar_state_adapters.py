"""E 线工人2：真实事件源 -> 13 状态引擎（src/avatar_state）适配层。

本模块只做三件事，不另建状态机：
1. avatar_id 校验与 bots.avatar_id 兼容迁移/回滚 SQL；
2. 把现有真实事件（内核 EventBus 单订阅，含 a2a PushHub 以
   push.* 进同一总线的 bot.status / task.lifecycle /
   approval.changed，B22 单订阅）映射进工人1 的 AvatarStateEngine；
3. D4 素材分发 / D5 埋点两个待 Hughes 定夺的配置开关（默认全关）。

实查结论（2026-12-16，基线 75ae3c8e）——诚实标注，不假装接入：
- 内核 publish_event 发出点只有三处文件：src/kernels/execution
  （goal_decomposed/plan_created/execution_*/task_*/action_*）、
  kernels.execution（action_failed/action_replayed*）、src/workflow/engine
  （workflow.run.*/workflow.approval.*）。这些事件的 data 里**没有**
  agent_id/bot_id（只有 goal_id/task_id/run_id 等），无法归属到具体
  员工：映射表已备好，但无归属事件一律丢弃并计数，绝不猜员工。
  上游补上 agent_id/bot_id 后同一映射自动生效。
- a2a PushHub 事件里 bot.status 带 bot_id（src/gateway/a2b.py
  set_bot_status），已接入。task.lifecycle 部分发出点带 bot_id；
  delegate pending approval.changed 带 bot_id=from_bot，
  workflow 审批决定/过期按 run inputs 归属发解除事件
  （mascot-producers），无归属时丢弃计数。
W1+E 集成对齐（2026-12-16）后真实发出点：
- 聊天 thinking/working/completed/error：JarvisAssistant 单管线
  _run_turn（chat / chat_stream 双传输外壳，agent_id = 本轮 bot_row.id，
  无 Bot 会话为固定 jarvis）；
- tool_running：ai.jarvis._execute_tool 真分发点 notify_tool_*
  单点发出（集成去重，归属 _avatar_agent_id()）；被治理闸/权限
  拒绝未执行的工具不发 start；
- listening：voice.session VoiceSession 真状态机 + wake 入口；
- paused：PermissionCenterService.set_paused 与 ai.employee
  Agent.pause/resume、gateway.a3m pause_bot；
- offline：Agent.stop/recover；
- awaiting_approval：审批请求创建/批准/驳回。
内核 EventBus 归属（mascot-producers）：goal/task/action 事件带
agent_id/task_id/run_id（确证 avatar bot.id 或 agent_claimed
真指派；合成占位不带）。仍未接入：无 pinned 的默认池 goal、
execution action_failed、MCP 旁路工具、模型纯文本提问、模型/设备
断连检测——均无归属丢弃计数或不检测，不冒充。
"""

from __future__ import annotations

import logging
import re
import sqlite3
import threading
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Tuple

from src.avatar_state import AvatarState, AvatarStateEngine

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# avatar_id 校验（manifest ~/workspace/jarvis-avatar-studio/manifest.json v1.1）
# ---------------------------------------------------------------------------

#: 吉祥物家族 14 款（jarvis-family-01..14），与 manifest.json avatars[].id 一致。
VALID_AVATAR_IDS: Tuple[str, ...] = tuple(
    "jarvis-family-%02d" % index for index in range(1, 15)
)

#: Jarvis 本体（manifest master），不可选作员工头像。
JARVIS_MASTER_AVATAR_ID = "jarvis-family-00"

#: 自定义上传头像（配合 bots.avatar_url 既有上传接口）。
CUSTOM_AVATAR_ID = "custom"

_AVATAR_ID_RE = re.compile(r"^jarvis-family-(\d{2})$")


def _avatar_id_judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import avatar_id_judgement as contract

    return contract.judge("avatar_id_judgement", params)


def _staged_bool(op, key, probe, stage):
    """Run one old-order probe; return (verdict action, probe exc)."""
    facts: dict[str, Any] = {"op": op}
    probe_exc = None
    try:
        facts[key] = bool(probe())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["outcome"] = "error"
        facts["error_stage"] = stage
        probe_exc = exc
    verdict = _avatar_id_judge(facts)
    return verdict.get("action"), probe_exc


def validate_avatar_id(value: Any) -> str:
    """校验并规范化 avatar_id，返回可落库的字符串。

    允许：空串/None（未绑定）、jarvis-family-01..14、"custom"。
    拒绝：jarvis-family-00（Jarvis 本体不可选）与其它一切值，
    抛 ValueError（中文原因，API 层转 422）。

    判定唯一权威是 TS 核心
    ``sidecar/src/avatar-id-judgement.ts``（IPC
    ``avatar_id.validate``，global_legacy 信封，
    dual-engine 263A）；本函数只按旧序分阶段探针
    （is None、isinstance str、strip、与 ""/"custom"/
    "jarvis-family-00" 等值及真值、正则 match 及真值、
    白名单 in），typed facts（outcome 枚举、等值/真值
    布尔、探针错误源）进 IPC，avatar_id 原文/清洗值/
    异常原文不进 IPC、本地回填，核心不可用 fail-closed
    抛错绝不编造放行。Python 旧判定已删。与
    registry.fields 版（store validate_avatar_id、
    allow_chief 门、str 强制转换）语义不同不合并。
    """
    facts: dict[str, Any] = {"op": "input"}
    probe_exc = None
    try:
        facts["is_none"] = value is None
        if not facts["is_none"]:
            facts["is_str"] = isinstance(value, str)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["outcome"] = "error"
        facts["error_stage"] = "isinstance"
        probe_exc = exc
    action = _avatar_id_judge(facts).get("action")
    if action == "return_empty":
        return ""
    if action == "raise_not_string":
        raise ValueError("avatar_id 必须是字符串")
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != "probe_strip":
        raise RuntimeError("头像 id 判定核心返回无效结果")
    clean = None
    empty_facts: dict[str, Any] = {"op": "empty"}
    probe_exc = None
    try:
        clean = value.strip()
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        empty_facts["outcome"] = "error"
        empty_facts["error_stage"] = "strip"
        probe_exc = exc
    else:
        try:
            empty_facts["is_empty"] = bool(clean == "")
        except BaseException as exc:  # noqa: BLE001 - probe
            empty_facts["outcome"] = "error"
            empty_facts["error_stage"] = "empty_eq_bool"
            probe_exc = exc
    action = _avatar_id_judge(empty_facts).get("action")
    if action == "return_clean":
        return clean
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != "probe_custom":
        raise RuntimeError("头像 id 判定核心返回无效结果")
    action, probe_exc = _staged_bool(
        "custom", "is_custom", lambda: clean == CUSTOM_AVATAR_ID,
        "custom_eq_bool")
    if action == "return_clean":
        return clean
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != "probe_master":
        raise RuntimeError("头像 id 判定核心返回无效结果")
    action, probe_exc = _staged_bool(
        "master", "is_master",
        lambda: clean == JARVIS_MASTER_AVATAR_ID, "master_eq_bool")
    if action == "raise_master":
        raise ValueError("jarvis-family-00 是 Jarvis 本体，不能选作员工头像")
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != "probe_match":
        raise RuntimeError("头像 id 判定核心返回无效结果")
    action, probe_exc = _staged_bool(
        "match", "has_match", lambda: _AVATAR_ID_RE.match(clean),
        "match_bool")
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action == "probe_member":
        action, probe_exc = _staged_bool(
            "member", "is_member",
            lambda: clean in VALID_AVATAR_IDS, "member")
        if action == "return_clean":
            return clean
        if action == "raise_probe" and probe_exc is not None:
            raise probe_exc
        if action != "raise_invalid":
            raise RuntimeError("头像 id 判定核心返回无效结果")
    elif action != "raise_invalid":
        raise RuntimeError("头像 id 判定核心返回无效结果")
    raise ValueError(
        "avatar_id 只认 jarvis-family-01..14、custom 或空（未绑定），"
        "收到的是：%s" % clean
    )


def is_valid_avatar_id(value: Any) -> bool:
    try:
        validate_avatar_id(value)
    except ValueError:
        return False
    return True


# ---------------------------------------------------------------------------
# bots.avatar_id 兼容迁移 / 回滚
# ---------------------------------------------------------------------------
#
# 迁移：老库 bots 表无 avatar_id 列时 ADD COLUMN ... DEFAULT ''，
# 已有行读出空串（未绑定），不丢任何已有数据；新库由 store 的
# _SCHEMA 直接建列。WorkbenchStore._init_db 已内联同一迁移（与
# avatar_url/shape 等列同惯例），这里的函数供外部脚本/测试复用。
# 回滚：ALTER TABLE bots DROP COLUMN avatar_id（SQLite >= 3.35；
# 本机 sqlite3 实测支持）。回滚只删这一列的绑定值，Bot 其它数据
# 不受影响；回滚后再打开新版 store 会自动把列加回（值为空串）。

AVATAR_ID_MIGRATION_SQL = (
    "ALTER TABLE bots ADD COLUMN avatar_id TEXT NOT NULL DEFAULT ''"
)
AVATAR_ID_ROLLBACK_SQL = "ALTER TABLE bots DROP COLUMN avatar_id"


def _bots_columns(conn: sqlite3.Connection) -> List[str]:
    return [row[1] for row in conn.execute("PRAGMA table_info(bots)")]


def ensure_avatar_id_column(conn: sqlite3.Connection) -> bool:
    """幂等补列；本次真的加了列返回 True，已有列返回 False。"""
    if "avatar_id" in _bots_columns(conn):
        return False
    conn.execute(AVATAR_ID_MIGRATION_SQL)
    conn.commit()
    return True


def rollback_avatar_id_column(conn: sqlite3.Connection) -> bool:
    """回滚删列；列不存在返回 False。只删 avatar_id 一列。"""
    if "avatar_id" not in _bots_columns(conn):
        return False
    conn.execute(AVATAR_ID_ROLLBACK_SQL)
    conn.commit()
    return True


# ---------------------------------------------------------------------------
# D4 素材分发 / D5 埋点：Hughes 2026-12-16 定版永久关闭。
# ---------------------------------------------------------------------------
#
# 不再是待定开关：环境变量也不能打开（旧 env 名保留仅供兼容读取
# 诊断，值一律忽略）。素材不随包分发（avatar_asset_url 返回 None）、
# 零新增埋点（record_avatar_telemetry 直接返回 False）。恢复须
# Hughes 新的明确决定并改代码，不许靠 env 悄悄打开。

ENV_ASSETS_BUNDLED = "JARVIS_AVATAR_ASSETS_BUNDLED"
ENV_TELEMETRY_ENABLED = "JARVIS_AVATAR_TELEMETRY_ENABLED"


@dataclass(frozen=True)
class AvatarFeatureConfig:
    """D4/D5 永久关闭快照（Hughes 2026-12-16 定版）。"""

    assets_bundled: bool = False
    telemetry_enabled: bool = False

    @classmethod
    def from_env(cls) -> "AvatarFeatureConfig":
        # 永久关闭：env 一律忽略，见上方定版说明。
        return cls(assets_bundled=False, telemetry_enabled=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assets_bundled": False,
            "telemetry_enabled": False,
            "assets_env": ENV_ASSETS_BUNDLED,
            "telemetry_env": ENV_TELEMETRY_ENABLED,
            "pending_hughes_decision": [],
            "permanently_off": ["D4素材随包分发", "D5新增埋点"],
        }


def get_feature_config() -> AvatarFeatureConfig:
    return AvatarFeatureConfig.from_env()


def avatar_asset_url(avatar_id: str) -> Optional[str]:
    """家族素材 URL；D4 永久关闭，一律返回 None，不随包分发素材。"""
    validate_avatar_id(avatar_id)
    return None


def record_avatar_telemetry(name: str, fields: Optional[Mapping] = None) -> bool:
    """埋点入口。D5 永久关闭：零埋点，什么都不写，返回 False。"""
    return False

# ---------------------------------------------------------------------------
# 事件源清单（诚实标注接入状态，API /config 原样暴露）
# ---------------------------------------------------------------------------


SOURCE_STATUS: List[Dict[str, Any]] = [
    {
        "source": "gateway.a2b bot.status (a2a PushHub)",
        "events": ["bot.status"],
        "status": "connected",
        "note": "带 bot_id，当前唯一可归属到员工的真实状态源；"
        "六种状态 thinking/working/researching/waiting_confirmation/done/error。",
    },
    {
        "source": "gateway.a2b task.lifecycle / approval.changed (a2a PushHub)",
        "events": ["task.lifecycle", "approval.changed"],
        "status": "partial",
        "note": "mascot-producers2 接通调用方：a2b delegate/human/"
        "缺材料/接管经 emit_task_event/emit_approval_event 发出；"
        "tasks_api retry/subtask 状态/batch assign+set_status 发 "
        "task.lifecycle（归属只认 assignee 为已存在员工，旧名字 id "
        "不归属）；MCP 写类建单发 approval.changed pending。"
        "无归属丢弃计数，不猜。",
    },
    {
        "source": "kernels.execution / workflow.engine (EventBus)",
        "events": [
            "goal_decomposed", "plan_created", "execution_started",
            "execution_resumed", "execution_completed", "task_started",
            "task_completed", "task_failed", "task_retrying",
            "action_completed", "action_failed",
            "workflow.approval.requested", "workflow.approval.expired",
            "workflow.run.completed", "workflow.run.failed",
            "workflow.run.cancelled",
        ],
        "status": "partial",
        "note": "mascot-producers 接通：kernel 事件带 agent_id/"
        "employee_id/task_id/run_id——goal 级用派活方确证的 "
        "avatar_agent_id（bot.id，ai_management 唯一命中解析/"
        "a3m 直传）或 pinned_agent，任务/动作级只认 agent_claimed "
        "真指派，合成占位 id 不带归属丢弃计数。planning="
        "goal_decomposed、thinking=execution_started/task_started、"
        "working=plan_created、tool_running=action_started、"
        "queued=task_queued、completed/error=task/execution 终态、"
        "idle=execution_cancelled。无 pinned/无确证 bot 的 goal "
        "仍无归属（默认管家池任务不冒充某员工）。execution "
        "action_failed 与 workflow 节点审批（inputs 无 from_bot/"
        "bot_id 时）仍无归属。",
    },
    {
        "source": "chat runtime (ai.jarvis JarvisAssistant)",
        "events": ["msg.sent", "plan.done", "task.done", "task.failed"],
        "status": "connected",
        "note": "W1 接通：chat/chat_stream 授权后 msg.sent(thinking)，"
        "生成轮 plan.done(working)，收尾 task.done/task.failed；"
        "agent_id 为本轮 bot_row.id，无 Bot 会话为固定 jarvis。",
    },
    {
        "source": "tool execution (ai.jarvis _execute_tool + kernel action)",
        "events": ["tool.start", "tool.end", "tool.error",
                   "action_started", "action_completed", "action_failed"],
        "status": "connected",
        "note": "聊天工具分发 + kernel 能力真分发（action_started "
        "在 scope 闸后、执行器调用前）双路，带 agent_id/task_id/"
        "run_id。mascot-producers2 补 MCP 旁路：网关 /v1/mcp/call 与 "
        "/servers/{name}/call 带 bot_id（确证员工）时真实执行前后 "
        "tool.start/tool.end/tool.error，写类待批先 awaiting、批准"
        "执行前 granted 解除；无 bot_id 机主手动调用不归属。",
    },
    {
        "source": "permission_center pause/approval",
        "events": ["agent.paused", "agent.resumed",
                   "approval.requested", "approval.granted",
                   "approval.rejected"],
        "status": "connected",
        "note": "W1 接通：set_paused 与审批请求创建/决定真实发出。",
    },
    {
        "source": "workflow approval decided/expired (workflow.engine)",
        "events": ["workflow.approval.requested",
                   "workflow.approval.decided",
                   "workflow.approval.expired"],
        "status": "partial",
        "note": "mascot-producers 接通解除路：决定/过期发事件，"
        "归属只认 run inputs 的 from_bot/bot_id（delegate 子任务、"
        "human decision 写入），approved->approval.granted、"
        "rejected/expired->approval.rejected，解除 awaiting_approval "
        "锁定。mascot-producers2 补普通 workflow 节点审批：运行 "
        "API bot_id 服务端确证后盖 inputs.bot_id（剥客户端自带归属"
        "键）、scheduler 触发 config.bot_id 同理，requested 进 "
        "awaiting、decided/expired 解除。无归属仍丢弃计数，"
        "不拿 submitted_by 冒充员工。",
    },
    {
        "source": "voice session (voice.session VoiceSession + wake)",
        "events": ["session.open", "idle.timeout"],
        "status": "connected",
        "note": "E 线接通：真实聆听进入发 session.open、会话关闭发 "
        "idle.timeout；VoiceSession 按构造 agent_id 归属，wake 常驻监听"
        "只归属 jarvis 本体，不冒充某位员工在聆听。",
    },
    {
        "source": "agent stop/recover + bot lifecycle (workbench)",
        "events": ["connection.restored", "connection.lost", "process.exit"],
        "status": "connected",
        "note": "Agent.stop->process.exit、recover->connection.restored；"
        "员工创建/恢复归档->connection.restored（idle）、归档->"
        "connection.lost（offline）、删除->process.exit（offline）。"
        "锁定态不由生命周期解除（引擎聚合）。mascot-producers2 补"
        "模型断连：test-connection/discover 真实失败、provider "
        "停用/删除 -> 默认模型绑该 provider 且无异 provider 备用"
        "模型的员工 connection.lost；真实成功且当前 offline 才 "
        "restored（不踩 working/锁定态，无定时器探活）。"
        "device-disconnect 补设备断连：设备-员工加法绑定"
        "（不可变 Agent ID+Space 快照，绑/解绑 API），撤销/心跳"
        "超时（有效 last_seen 超阈值、机会式评估挂真实请求路径，"
        "无定时器冒充）只对绑定员工发 lost，claim/verify/relay "
        "登记/auth 换令牌真实成功且当前 offline 才 restored，"
        "无绑定丢弃计数；进程重启后无事件员工 API 呈 offline"
        "（no_runtime_event_yet），不冒充待命。",
    },
    {
        "source": "agent pause/resume (ai.employee Agent, gateway.a3m)",
        "events": ["agent.paused", "agent.resumed"],
        "status": "connected",
        "note": "E 线接通：Agent.pause/resume 与 a3m pause_bot 真中止后发出。",
    },
    {
        "source": "ai.employee Employee.current_status()",
        "events": [],
        "status": "not_connected",
        "note": "可读状态函数非事件源，网关 Bot 流程不持有 Employee "
        "实例；仅提供 map_employee_status 纯映射，未接线。",
    },
    {
        "source": "team delegate (ai.team_service via TeamOrchestrator)",
        "events": ["collaboration.started", "collaboration.ended"],
        "status": "connected",
        "note": "F4 接通：team_service 派活经 TeamOrchestrator 异步执行"
        "真实开始/结束时对执行者与派活者发 Collaborating 活动"
        "（Working 活动类型，非第 14 状态）；审批待批的 delegate_subtask"
        "不发协作（还没真正派下去，不冒充）。",
    },
    {
        "source": "waiting/blocked (jarvis clarification / employee "
        "dependencies / a2b missing-material / collaboration no-model)",
        "events": ["dependency.blocked", "dependency.resolved",
                   "user_input.required", "user_input.received"],
        "status": "connected",
        "note": "waiting_for_input 生产者（mascot-waiting 真触发点）："
        "①工具 needs_clarification 轮末 ②本地无模型提醒澄清反问"
        "（NeedsClarification）③模型纯文本末句明确索取问句窄检测"
        "（waiting-persist-recover：末句问句+索取标记才命中，"
        "无问号祈使/非末句/反问/引用代码块/泛泛收尾不检测不猜，"
        "结构化信号优先），均发 USER_INPUT_REQUIRED 带 "
        "employee_id/task_id=chat:{principal}:turn:{n}/run_id="
        "correlation/session_id/prompt 所等信息/引擎 seq；用户在该"
        "员工同会话聊天回复，msg.sent 按 waiting_tasks 逐作用域发 "
        "USER_INPUT_RECEIVED 退出锁定（聚合被其他执行任务抑制时"
        "同样解锁，异会话回复不解锁）。其他作用域真在执行时员工"
        "不标 waiting（waiting_tasks 仍暴露），仅排队不抑制。"
        "等输入与等依赖分开：缺材料/依赖=blocked，补材料走 "
        "material-supplied 发 dependency.resolved，不冒充 "
        "USER_INPUT_RECEIVED；plans 步骤 blocked 无结构化原因分类"
        "（等回话还是等依赖不能确证）保持 blocked 不猜。"
        "持久恢复（mascot-persist+waiting-persist-recover）："
        "事件日志落盘，重启后 waiting/blocked 锁定态原样恢复"
        "（prompt/task/run/session/seq 全在），回复仍逐作用域"
        "解除、异会话不解锁、waiting 与 blocked 互不解锁；"
        "落盘失败降级纯内存时该进程事件重启丢失，status 暴露"
        "persist_error/record_errors 不冒充已持久。"
        "blocked 生产者：Employee 依赖未满足分派/run_workflow、"
        "a2b 缺材料（waiting_on=Hughes）、collaboration 没配模型；"
        "解除源：依赖满足分派、material-supplied 端点、队员后来真"
        "完成（模型已配证据），均同 task_id 发 dependency.resolved。"
        "等人拍板仍是审批背书（waiting_human=approval.requested）；"
        "plans 步骤 blocked：assignee 固定角色/created_by 不能确证"
        "员工归属，无 bot_id 不猜员工、不发事件；步骤自带 bot_id"
        "（派活方真派给某员工时写入）才发 blocked/resolved"
        "（task_id=plan:{id}:step:{n}，mascot13b）。写入方"
        "（mascot-live，能确证才写）：POST /v1/plans 顶层 bot_id"
        "整计划派活、routines create_plan 的 agent_bot 到点确证"
        "后写入；无命中/重名不写，teach/email 无归属不写。",
    },
    {
        "source": "D4 打包管线 / D5 埋点 sink",
        "events": [],
        "status": "permanently_off",
        "note": "Hughes 2026-12-16 定版永久关闭；env 不能打开，"
        "不分发素材、零新增埋点。",
    },
]


# ---------------------------------------------------------------------------
# 映射表：现有真实事件 -> 引擎事件名（src/avatar_state EVENT_STATE_MAP）
# ---------------------------------------------------------------------------

#: 内核 EventBus 事件 type -> 引擎事件 type。None = 明确不映射。
KERNEL_EVENT_MAP: Dict[str, Optional[str]] = {
    "goal_decomposed": "plan.started",       # 拆解出任务 -> 规划
    "plan_created": "plan.done",             # 计划就绪 -> 工作中
    "execution_started": "task.accepted",    # 开始执行 -> 思考
    "execution_resumed": "plan.done",        # 恢复执行 -> 工作中
    "execution_completed": "task.done",      # -> 已完成（瞬态回待命）
    "task_started": "task.accepted",
    "task_completed": "task.done",
    "task_failed": "task.failed",            # -> 异常（锁定）
    "task_retrying": "user.retry",           # -> 思考
    "action_started": "tool.start",          # 内核能力真分发 -> 工具运行
    "action_completed": "tool.end",          # 动作完成 -> 工作中/待命
    "action_failed": "tool.error",           # -> 异常（锁定）
    "task_queued": "task.queued",            # 任务层排队（非员工状态）
    "execution_cancelled": "user.cancel",    # 用户中止 -> 待命
    "action_replayed": None,                 # 幂等回放，不改变状态
    "action_replayed_unknown": None,         # 结果未知，不猜状态
    "workflow.approval.requested": "approval.requested",
    "workflow.approval.expired": "approval.rejected",
    # workflow.approval.decided 按 data.decision 分流，见 apply_kernel_event。
    "workflow.run.completed": "task.done",
    "workflow.run.failed": "task.failed",
    "workflow.run.cancelled": "user.cancel",
    "workflow.notification": None,
    # 四类真实发出点若经 EventBus 发布同名事件亦可归属（data 带 agent_id）。
    "tool.start": "tool.start",
    "tool.end": "tool.end",
    "tool.error": "tool.error",
    "session.open": "session.open",
    "agent.paused": "agent.paused",
    "agent.resumed": "agent.resumed",
    "connection.lost": "connection.lost",
    "connection.restored": "connection.restored",
    "process.exit": "process.exit",
    # 13 状态增量（data 带 agent_id 时归属）
    "user_input.required": "user_input.required",
    "user_input.received": "user_input.received",
    "USER_INPUT_REQUIRED": "user_input.required",
    "USER_INPUT_RECEIVED": "user_input.received",
    "dependency.blocked": "dependency.blocked",
    "dependency.resolved": "dependency.resolved",
    "DEPENDENCY_BLOCKED": "dependency.blocked",
    "DEPENDENCY_RESOLVED": "dependency.resolved",
    "task.queued": "task.queued",
    "collaboration.started": "collaboration.started",
    "collaboration.ended": "collaboration.ended",
}

#: a2b bot.status 六种状态 -> 引擎事件 type。
BOT_STATUS_EVENT_MAP: Dict[str, str] = {
    "thinking": "task.accepted",
    "working": "plan.done",
    "researching": "plan.done",
    "waiting_confirmation": "approval.requested",
    "done": "task.done",
    "error": "task.failed",
}

#: a2b task.lifecycle 的 event 字段 -> 引擎事件 type。
TASK_LIFECYCLE_EVENT_MAP: Dict[str, Optional[str]] = {
    "created": None,                # 刚创建还没开始，不表演
    "started": "task.accepted",
    "taken_over": "plan.done",
    "waiting_human": "approval.requested",
    "waiting_material": "dependency.blocked",  # 缺材料受阻，非审批
    "completed": "task.done",
    "done": "task.done",
    "failed": "task.failed",
    "cancelled": "user.cancel",
    "paused": "agent.paused",
    "resumed": "agent.resumed",
    # 13 状态增量：waiting_human 是审批背书，保持 approval.requested；
    # 下面为新生产者约定名（带 bot_id 才归属）。
    "queued": "task.queued",
    "waiting_input": "user_input.required",
    "input_received": "user_input.received",
    "blocked": "dependency.blocked",
    "stuck": "dependency.blocked",
    "unblocked": "dependency.resolved",
    "collaborating": "collaboration.started",
    "collaboration_ended": "collaboration.ended",
}

#: a2b approval.changed 的 status 字段 -> 引擎事件 type。
APPROVAL_STATUS_EVENT_MAP: Dict[str, Optional[str]] = {
    "pending": "approval.requested",
    "approved": "approval.granted",
    "rejected": "approval.rejected",
    "expired": "approval.rejected",
}

#: Employee.current_status() 取值 -> 13 状态（纯映射，未接线）。
EMPLOYEE_STATUS_MAP: Dict[str, AvatarState] = {
    "idle": AvatarState.IDLE,
    "running": AvatarState.WORKING,
    "error": AvatarState.ERROR,
    "completed": AvatarState.COMPLETED,
    "disabled": AvatarState.PAUSED,
}


def map_employee_status(status: str) -> Optional[AvatarState]:
    return EMPLOYEE_STATUS_MAP.get(str(status or "").strip().lower())


_AGENT_ID_KEYS = ("agent_id", "bot_id", "employee_id", "assigned_agent", "botId")


def extract_agent_id(data: Any) -> Optional[str]:
    """从事件 data 里取员工归属；取不到返回 None（绝不猜）。"""
    if not isinstance(data, Mapping):
        return None
    for key in _AGENT_ID_KEYS:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _extract_run_id(data: Any) -> Optional[str]:
    if isinstance(data, Mapping):
        for key in ("run_id", "correlation_id"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _extract_task_id(data: Any) -> Optional[str]:
    if isinstance(data, Mapping):
        value = data.get("task_id")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


# ---------------------------------------------------------------------------
# 适配统计（丢弃也要看得见）
# ---------------------------------------------------------------------------

_stats_lock = threading.Lock()
_stats: Dict[str, int] = {
    "received": 0,
    "applied": 0,
    "dropped_unattributed": 0,
    "dropped_unmapped": 0,
    "blocked_locked": 0,
}


def _bump(key: str, amount: int = 1) -> None:
    with _stats_lock:
        _stats[key] = _stats.get(key, 0) + amount


def get_adapter_stats() -> Dict[str, int]:
    with _stats_lock:
        return dict(_stats)


def reset_adapter_stats() -> None:
    with _stats_lock:
        for key in _stats:
            _stats[key] = 0

# ---------------------------------------------------------------------------
# 引擎单例（API 与适配层共用一个进程内引擎）
# ---------------------------------------------------------------------------


_engine: Optional[AvatarStateEngine] = None
_engine_lock = threading.Lock()
_persist_store: Any = None
_persist_error: str | None = None


def _persistence_enabled() -> bool:
    from src.common.env_parse import env_flag

    return env_flag("JARVIS_AVATAR_STATE_PERSIST", True)


def _avatar_state_db_path() -> str:
    from pathlib import Path

    from src.common.data_paths import resolve_store_path

    return resolve_store_path(
        "avatar_state.db",
        Path(__file__).resolve().parents[1] / "data" / "avatar_state.db",
        env_var="JARVIS_AVATAR_STATE_DB",
    )


def get_avatar_engine() -> AvatarStateEngine:
    """进程内单例引擎；首次创建时从事件日志恢复（mascot-persist）。

    锁定态（Waiting/Blocked 等）跨网关重启保留，瞬时执行态过期
    回 idle，seq 不回退。持久化初始化失败记日志并降级纯内存
    （status 暴露 persist_error，绝不假装已持久），不阻断启动。
    JARVIS_AVATAR_STATE_PERSIST=0 显式关闭。
    """
    global _engine, _persist_store, _persist_error
    with _engine_lock:
        if _engine is None:
            engine = AvatarStateEngine()
            if _persistence_enabled():
                try:
                    from src.avatar_state.persistence import (
                        attach_persistence,
                    )

                    _persist_store = attach_persistence(
                        engine, _avatar_state_db_path())
                    _persist_error = None
                    logger.info(
                        "avatar state restored: %s",
                        _persist_store.status()["restore"])
                except Exception as exc:  # noqa: BLE001
                    _persist_store = None
                    _persist_error = f"{type(exc).__name__}: {exc}"
                    logger.warning(
                        "avatar state persistence unavailable, "
                        "in-memory only", exc_info=True)
            _engine = engine
        return _engine


def avatar_persistence_status() -> dict[str, Any]:
    """持久化状态（/v1/avatar-state/config 暴露，供核查不假装）。"""
    if _persist_store is not None:
        return _persist_store.status()
    return {
        "enabled": _persistence_enabled(),
        "db_path": _avatar_state_db_path()
        if _persistence_enabled() else None,
        "persist_error": _persist_error,
        "note": "engine not created yet or persistence unavailable",
    }


def reset_avatar_engine() -> AvatarStateEngine:
    """测试用：换一个全新纯内存引擎并清统计（不读不写落盘日志，
    保持既有测试语义；不影响已订阅的旧引擎回调）。"""
    global _engine, _persist_store, _persist_error
    with _engine_lock:
        old_store = _persist_store
        _engine = AvatarStateEngine()
        _persist_store = None
        _persist_error = None
        engine = _engine
    if old_store is not None:
        # 关旧持久连接，释放 WAL/文件锁，不留悬空句柄。
        try:
            old_store.close()
        except Exception:  # noqa: BLE001 - 释放失败不拖垮重置
            logger.warning("avatar persist store close failed",
                           exc_info=True)
    reset_adapter_stats()
    return engine


def emit_runtime_event(
    agent_id: str,
    event_type: str,
    *,
    task_id: Optional[str] = None,
    session_id: Optional[str] = None,
    payload: Optional[Mapping] = None,
) -> bool:
    """Runtime 真实事件直发 11 状态引擎（W1 发出点统一入口）。

    调用方是真实执行点本身（聊天轮次、工具分发、暂停、审批），
    agent_id 已在调用处归属（bot_row.id 或固定 jarvis），这里
    不猜归属：agent_id 为空直接丢弃计数。永不抛异常——状态
    表演失败绝不拖垮聊天/工具/权限业务。

    锁定态处理：error 锁定后用户再发消息（msg.sent）即重试，
    先发 user.retry 解锁再进 thinking；paused / awaiting_approval
    锁定不因聊天事件解除（暂停须 resume、审批须决定），引擎
    按锁定规则拦截并计数。
    """
    _bump("received")
    value = str(agent_id or "").strip()
    if not value:
        _bump("dropped_unattributed")
        return False
    try:
        engine = get_avatar_engine()
        if event_type == "msg.sent":
            current = engine.snapshot(value)
            if current.state is AvatarState.ERROR:
                engine.emit(value, "user.retry", task_id=task_id)
            # 用户在该员工聊天里回复 = 等待的输入已收到（真实解除，
            # mascot-waiting）：按 waiting_tasks 逐作用域发
            # USER_INPUT_RECEIVED（同 task_id/run_id 对位），不看聚合
            # 态——聚合被其他执行任务抑制时回复同样要能解锁；任务级
            # waiting 也不能靠员工级事件蒙混。session 两边都已知且
            # 不同 = 在别的会话说话，不是这条等待的答复，不解锁；
            # 任一边未知按旧口径兼容（存量无 session 明细）。
            # 聊天澄清轮（task_id=chat:…）输入收到即该轮关闭。
            for item in current.waiting_tasks:
                wait_session = item.get("session_id")
                if (
                    session_id and wait_session
                    and str(wait_session) != str(session_id)
                ):
                    continue
                wait_task = item.get("task_id")
                received_payload: Dict[str, Any] = {
                    "source_event": "USER_INPUT_RECEIVED",
                    "employee_id": value,
                }
                if isinstance(wait_task, str) and wait_task.startswith(
                    "chat:"
                ):
                    received_payload["task_completed"] = True
                engine.emit(
                    value, "user_input.received",
                    task_id=wait_task if isinstance(wait_task, str)
                    else None,
                    session_id=session_id,
                    run_id=item.get("run_id")
                    if isinstance(item.get("run_id"), str) else None,
                    payload=received_payload,
                )
        elif event_type in ("plan.done", "task.done"):
            # 同一轮工具失败进 error 锁定后，Runtime 继续生成/完成
            # 是真实恢复：先解锁再进 working/completed，否则员工
            # 永远卡在异常（与实际已回复矛盾）。
            current = engine.snapshot(value)
            if current.state is AvatarState.ERROR:
                engine.emit(value, "user.ack", task_id=task_id)
        result = engine.emit(
            value, event_type, task_id=task_id, session_id=session_id,
            payload=dict(payload or {}),
        )
    except Exception:  # noqa: BLE001 - 状态发出失败不拖垮业务
        logger.warning("avatar runtime emit failed: %s %s",
                       value, event_type, exc_info=True)
        return False
    if result.applied:
        _bump("applied")
    elif result.reason.value == "blocked_locked":
        _bump("blocked_locked")
    elif result.reason.value == "unknown_type":
        _bump("dropped_unmapped")
    return result.applied


# 锁定态的解除事件（bot.status 是权威当前状态：状态从锁定态变走，
# 说明审批已决/异常已处理，先发解除事件再发目标事件，否则引擎会
# 按锁定规则拦截新状态，员工永远卡在等待审批/异常）。
_UNLOCK_FOR_STATE = {
    AvatarState.AWAITING_APPROVAL: "approval.granted",
    AvatarState.ERROR: "user.ack",
    AvatarState.PAUSED: "agent.resumed",
    AvatarState.WAITING_FOR_INPUT: "user_input.received",
    AvatarState.BLOCKED: "dependency.resolved",
}


def _emit(
    engine: AvatarStateEngine,
    agent_id: str,
    engine_type: str,
    *,
    task_id: Optional[str] = None,
    run_id: Optional[str] = None,
    payload: Optional[Mapping] = None,
    authoritative: bool = False,
) -> bool:
    """发一个引擎事件；authoritative 时先解除与目标冲突的锁定态。"""
    if authoritative:
        current = engine.snapshot(agent_id)
        unlock = _UNLOCK_FOR_STATE.get(current.state)
        target_state = None
        from src.avatar_state import EVENT_STATE_MAP

        target_state = EVENT_STATE_MAP.get(engine_type)
        if unlock and current.state is not target_state:
            engine.emit(agent_id, unlock, task_id=task_id, run_id=run_id)
    result = engine.emit(
        agent_id, engine_type, task_id=task_id, run_id=run_id,
        payload=dict(payload or {}),
    )
    if result.applied:
        _bump("applied")
    elif result.reason.value == "blocked_locked":
        _bump("blocked_locked")
    return result.applied


# ---------------------------------------------------------------------------
# 真实发出点直连入口（tool/voice/pause/offline 四类）
# ---------------------------------------------------------------------------
#
# 发出点只调用这些函数：归属校验（agent_id 非空才发，绝不猜）、
# 异常隔离（状态注入失败绝不拖垮工具/语音/生命周期主流程）、
# 统计与 SSE 同流都收敛在这里。返回是否被引擎接受。

def _notify(
    agent_id: Any,
    engine_type: str,
    *,
    task_id: Optional[str] = None,
    session_id: Optional[str] = None,
    payload: Optional[Mapping] = None,
    run_id: Optional[str] = None,
) -> bool:
    clean = agent_id.strip() if isinstance(agent_id, str) else ""
    if not clean:
        _bump("received")
        _bump("dropped_unattributed")
        return False
    try:
        _bump("received")
        result = get_avatar_engine().emit(
            clean,
            engine_type,
            task_id=task_id or None,
            session_id=session_id or None,
            run_id=run_id or None,
            payload=dict(payload or {}),
        )
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮发出方
        logger.warning("avatar notify %s failed", engine_type, exc_info=True)
        return False
    if result.applied:
        _bump("applied")
    elif result.reason.value == "blocked_locked":
        _bump("blocked_locked")
    return result.applied


def notify_tool_started(agent_id: Any, tool_name: str = "",
                        task_id: Optional[str] = None) -> bool:
    return _notify(agent_id, "tool.start", task_id=task_id,
                   payload={"source_event": "tool.start",
                            "tool": str(tool_name or "")})


def notify_tool_finished(agent_id: Any, tool_name: str = "",
                         success: bool = True,
                         task_id: Optional[str] = None,
                         has_active_task: Optional[bool] = None) -> bool:
    payload: Dict[str, Any] = {
        "source_event": "tool.end" if success else "tool.error",
        "tool": str(tool_name or ""),
    }
    if isinstance(has_active_task, bool):
        payload["has_active_task"] = has_active_task
    return _notify(agent_id, "tool.end" if success else "tool.error",
                   task_id=task_id, payload=payload)


def _notify_source_event(agent_id: Any, engine_type: str, source_event: str,
                         *, task_id: Optional[str] = None,
                         session_id: Optional[str] = None,
                         payload: Optional[Mapping] = None) -> bool:
    """source_event 通知唯一判定（backend-five25）：listening/agent/
    connection 六路此前逐字复制 payload 组装（connection 两路允许
    调用方 payload 覆盖 source_event，口径保留）。"""
    merged = {"source_event": source_event}
    if payload is not None:
        merged.update(dict(payload))
    return _notify(agent_id, engine_type, task_id=task_id,
                   session_id=session_id, payload=merged)


def notify_listening_started(agent_id: Any,
                             session_id: Optional[str] = None) -> bool:
    return _notify_source_event(agent_id, "session.open", "voice.listening",
                                session_id=session_id)


def notify_listening_ended(agent_id: Any,
                           session_id: Optional[str] = None) -> bool:
    return _notify_source_event(agent_id, "idle.timeout", "voice.off",
                                session_id=session_id)


def notify_agent_paused(agent_id: Any,
                        task_id: Optional[str] = None) -> bool:
    return _notify_source_event(agent_id, "agent.paused", "agent.paused",
                                task_id=task_id)


def notify_agent_resumed(agent_id: Any,
                         task_id: Optional[str] = None) -> bool:
    return _notify_source_event(agent_id, "agent.resumed", "agent.resumed",
                                task_id=task_id)


def notify_connection_lost(agent_id: Any,
                           payload: Optional[Mapping] = None) -> bool:
    return _notify_source_event(agent_id, "connection.lost", "connection.lost",
                                payload=payload or {})


def notify_connection_restored(agent_id: Any,
                               payload: Optional[Mapping] = None) -> bool:
    return _notify_source_event(
        agent_id, "connection.restored", "connection.restored",
        payload=payload or {})


def notify_process_exit(agent_id: Any) -> bool:
    return _notify(agent_id, "process.exit",
                   payload={"source_event": "process.exit"})


def resolve_known_bot_id(bot_id: Any) -> str:
    """确证员工归属：bot_id 必须是已存在员工（或 jarvis 本体）才返回。

    MCP 旁路 / workflow 运行 / 任务台账等新生产者的归属闸：调用方
    声称的 bot_id/assignee_id 若不是真员工（旧台账名字 id、伪造、
    已删除），返回 "" 走无归属丢弃计数，绝不为不存在的员工造状态。
    查不到员工库时同样返回 ""（不猜）。
    """
    clean = bot_id.strip() if isinstance(bot_id, str) else ""
    if not clean:
        return ""
    if clean == "jarvis":
        return clean
    try:
        from src.workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot_unscoped(clean)
    except Exception:  # noqa: BLE001 - 员工库不可用不猜归属
        logger.warning("resolve_known_bot_id lookup failed", exc_info=True)
        return ""
    if bot is None or bot.get("archived"):
        return ""
    return clean


def resolve_bot_space_id(bot_id: Any) -> str:
    """员工所属 Space（服务端盖章来源）：只认员工记录的 space_id。

    workflow durable 身份由此盖章，客户端声称的 space 不作数；
    员工不存在/已归档/未归属 Space/员工库不可用一律返回 ""
    （无 Space 身份，如实不用 durable，不猜不伪造）。
    """
    clean = bot_id.strip() if isinstance(bot_id, str) else ""
    if not clean or clean == "jarvis":
        return ""
    try:
        from src.workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot_unscoped(clean)
    except Exception:  # noqa: BLE001 - 员工库不可用不猜 Space
        logger.warning("resolve_bot_space_id lookup failed", exc_info=True)
        return ""
    if bot is None or bot.get("archived"):
        return ""
    return str(bot.get("space_id") or "").strip()


def notify_user_input_required(
    agent_id: Any, prompt: str = "", task_id: Optional[str] = None,
    run_id: Optional[str] = None, session_id: Optional[str] = None,
) -> bool:
    """等待用户输入（锁定态，显示等待内容 prompt）。

    USER_INPUT_REQUIRED 带 employee_id/task_id/run_id/session_id 与
    所等信息 prompt/waiting_for，序号 seq 由引擎分配并进 detail/
    waiting_tasks（mascot-waiting）。等输入与等依赖（blocked）分开：
    本事件只由 USER_INPUT_RECEIVED 解除，dependency.resolved 不解。
    """
    clean = agent_id.strip() if isinstance(agent_id, str) else ""
    return _notify(
        agent_id, "user_input.required", task_id=task_id, run_id=run_id,
        session_id=session_id,
        payload={
            "source_event": "USER_INPUT_REQUIRED",
            "employee_id": clean,
            "task_id": task_id,
            "run_id": run_id,
            "session_id": session_id,
            "prompt": str(prompt or ""),
            "waiting_for": str(prompt or ""),
        },
    )


def notify_user_input_received(
    agent_id: Any, task_id: Optional[str] = None,
    run_id: Optional[str] = None, has_active_task: Optional[bool] = None,
    session_id: Optional[str] = None, task_completed: bool = False,
) -> bool:
    """输入已收到（Hughes 回复/补信息），退出 waiting 锁定。

    task_completed=True 表示该等待所属轮次/任务随输入关闭
    （聊天澄清轮），任务层 completed；否则回 working 继续执行。
    """
    clean = agent_id.strip() if isinstance(agent_id, str) else ""
    payload: Dict[str, Any] = {
        "source_event": "USER_INPUT_RECEIVED",
        "employee_id": clean,
        "task_id": task_id,
        "run_id": run_id,
        "session_id": session_id,
    }
    if isinstance(has_active_task, bool):
        payload["has_active_task"] = has_active_task
    if task_completed:
        payload["task_completed"] = True
    return _notify(
        agent_id, "user_input.received", task_id=task_id, run_id=run_id,
        session_id=session_id,
        payload=payload,
    )


def notify_dependency_blocked(
    agent_id: Any, reason: str = "", waiting_on: str = "",
    task_id: Optional[str] = None, run_id: Optional[str] = None,
) -> bool:
    """依赖受阻（锁定态，显示原因 + 等待对象）。"""
    return _notify(
        agent_id, "dependency.blocked", task_id=task_id, run_id=run_id,
        payload={
            "source_event": "DEPENDENCY_BLOCKED",
            "reason": str(reason or ""),
            "waiting_on": str(waiting_on or ""),
        },
    )


def _notify_resolved_like(agent_id: Any, event: str, source_event: str,
                          task_id: Optional[str] = None,
                          run_id: Optional[str] = None,
                          has_active_task: Optional[bool] = None) -> bool:
    """解除类通知唯一判定（backend-five23）：dependency.resolved 与
    collaboration.ended 此前逐字复制 payload 组装（has_active_task
    只在 bool 时带）。"""
    payload: Dict[str, Any] = {"source_event": source_event}
    if isinstance(has_active_task, bool):
        payload["has_active_task"] = has_active_task
    return _notify(
        agent_id, event, task_id=task_id, run_id=run_id, payload=payload)


def notify_dependency_resolved(
    agent_id: Any, task_id: Optional[str] = None,
    run_id: Optional[str] = None, has_active_task: Optional[bool] = None,
) -> bool:
    return _notify_resolved_like(
        agent_id, "dependency.resolved", "DEPENDENCY_RESOLVED",
        task_id=task_id, run_id=run_id, has_active_task=has_active_task)


def notify_task_queued(
    agent_id: Any, task_id: str, run_id: Optional[str] = None,
) -> bool:
    """任务排队（任务层 queued，非员工状态）。"""
    return _notify(
        agent_id, "task.queued", task_id=task_id, run_id=run_id,
        payload={"source_event": "task.queued"},
    )


def notify_collaboration_started(
    agent_id: Any, collaborators: Any = None, step: str = "",
    task_id: Optional[str] = None, run_id: Optional[str] = None,
) -> bool:
    """协作开始（Working 活动类型，非第 14 状态）。"""
    return _notify(
        agent_id, "collaboration.started", task_id=task_id, run_id=run_id,
        payload={
            "source_event": "collaboration.started",
            "collaborators": [str(item) for item in (collaborators or [])],
            "step": str(step or ""),
        },
    )


def notify_collaboration_ended(
    agent_id: Any, task_id: Optional[str] = None,
    run_id: Optional[str] = None, has_active_task: Optional[bool] = None,
) -> bool:
    return _notify_resolved_like(
        agent_id, "collaboration.ended", "collaboration.ended",
        task_id=task_id, run_id=run_id, has_active_task=has_active_task)


def apply_kernel_event(engine: AvatarStateEngine, event: Any) -> bool:
    """把一个内核 EventBus 事件映射进引擎。生效返回 True。

    event 可以是 kernels.event.Event（有 .type/.data）或 dict
    （{"type":..., "data":{...}}）。无映射或无员工归属时丢弃计数。

    B22 单订阅：a2a PushHub 已是内核 EventBus 门面，推送以
    ``push.<type>`` 进同一总线；本适配层只订内核一份，push.*
    在此转 apply_push_event 映射，不再另订 PushHub 队列 +
    消费线程（双订阅已删）。受众语义不变：进程内可信订阅者
    （原队列 viewer=None 同口径，全量接收后按归属映射/丢弃）。
    """
    if isinstance(event, Mapping):
        event_type = str(event.get("type") or "")
        data = event.get("data")
        metadata = event.get("metadata")
    else:
        event_type = str(getattr(event, "type", "") or "")
        data = getattr(event, "data", None)
        metadata = getattr(event, "metadata", None)
    if event_type.startswith("push."):
        push_type = ""
        if isinstance(metadata, Mapping):
            push_type = str(metadata.get("push_type") or "")
        return apply_push_event(engine, {
            "type": push_type or event_type[len("push."):],
            "data": data if isinstance(data, Mapping) else {},
        })
    _bump("received")
    if event_type == "workflow.approval.decided":
        # 审批决定真生产者：approved -> granted（回工作中），
        # rejected -> rejected（回待命）；其它值不猜，丢弃计数。
        decision = str(data.get("decision") or "") if isinstance(
            data, Mapping) else ""
        engine_type = {
            "approved": "approval.granted",
            "rejected": "approval.rejected",
        }.get(decision)
    else:
        engine_type = KERNEL_EVENT_MAP.get(event_type)
    if engine_type is None:
        _bump("dropped_unmapped")
        return False
    agent_id = extract_agent_id(data)
    if agent_id is None:
        _bump("dropped_unattributed")
        return False
    payload: Dict[str, Any] = {
        "source_event": event_type, "employee_id": agent_id}
    if isinstance(data, Mapping):
        if isinstance(data.get("has_active_task"), bool):
            payload["has_active_task"] = data["has_active_task"]
        for key in ("prompt", "question", "reason", "waiting_on",
                    "waiting_for", "dependency", "step", "collaborators",
                    "tool", "capability_id", "goal_id", "approval_id",
                    "decision", "name"):
            if key in data:
                payload[key] = data[key]
    task_id = _extract_task_id(data)
    if engine_type == "user.cancel" and not task_id:
        # goal 级中止：逐任务作用域发 cancel（error/执行态回 idle；
        # waiting/blocked 锁定引擎拦截、不由此解除），再发员工级。
        applied = False
        for scope_task, scope_state in engine.snapshot(agent_id).tasks.items():
            if scope_state is not AvatarState.IDLE:
                result = engine.emit(
                    agent_id, "user.cancel", task_id=scope_task,
                    run_id=_extract_run_id(data), payload=payload)
                applied = applied or result.applied
        return _emit(
            engine, agent_id, engine_type, run_id=_extract_run_id(data),
            payload=payload,
        ) or applied
    return _emit(
        engine, agent_id, engine_type,
        task_id=task_id, run_id=_extract_run_id(data),
        payload=payload,
    )


def apply_push_event(engine: AvatarStateEngine, event: Any) -> bool:
    """把一个 a2a PushHub 事件（{"type","at","data"}）映射进引擎。"""
    _bump("received")
    if not isinstance(event, Mapping):
        _bump("dropped_unmapped")
        return False
    event_type = str(event.get("type") or "")
    data = event.get("data") if isinstance(event.get("data"), Mapping) else {}

    if event_type == "bot.status":
        agent_id = extract_agent_id(data)
        engine_type = BOT_STATUS_EVENT_MAP.get(str(data.get("status") or ""))
        if engine_type is None:
            _bump("dropped_unmapped")
            return False
        if agent_id is None:
            _bump("dropped_unattributed")
            return False
        # bot.status 是权威当前状态，允许解除锁定态（见 _emit）。
        return _emit(
            engine, agent_id, engine_type,
            payload={"source_event": "bot.status",
                     "bot_status": str(data.get("status") or "")},
            authoritative=True,
        )

    if event_type == "task.lifecycle":
        engine_type = TASK_LIFECYCLE_EVENT_MAP.get(
            str(data.get("event") or data.get("status") or "")
        )
        if engine_type is None:
            _bump("dropped_unmapped")
            return False
        agent_id = extract_agent_id(data)
        if agent_id is None:
            _bump("dropped_unattributed")
            return False
        payload = {"source_event": "task.lifecycle"}
        for key in ("prompt", "question", "reason", "waiting_on",
                    "waiting_for", "dependency", "step", "collaborators",
                    "title"):
            if key in data:
                payload[key] = data[key]
        if engine_type == "user_input.required" and not payload.get("prompt"):
            payload["prompt"] = str(data.get("title") or "")
        if engine_type == "dependency.blocked" and not payload.get("reason"):
            payload["reason"] = str(
                data.get("missing") or data.get("title") or ""
            )
        if engine_type == "dependency.blocked" and not payload.get(
            "waiting_on"
        ):
            payload["waiting_on"] = str(data.get("waiting_on") or "")
        return _emit(
            engine, agent_id, engine_type,
            task_id=_extract_task_id(data), run_id=_extract_run_id(data),
            payload=payload,
        )

    if event_type == "approval.changed":
        engine_type = APPROVAL_STATUS_EVENT_MAP.get(
            str(data.get("status") or "")
        )
        if engine_type is None:
            _bump("dropped_unmapped")
            return False
        agent_id = extract_agent_id(data)
        if agent_id is None:
            _bump("dropped_unattributed")
            return False
        return _emit(
            engine, agent_id, engine_type,
            task_id=_extract_task_id(data), run_id=_extract_run_id(data),
            payload={"source_event": "approval.changed",
                     "employee_id": agent_id,
                     "approval_id": str(data.get("approval_id") or "")},
        )

    _bump("dropped_unmapped")
    return False


# ---------------------------------------------------------------------------
# 接线：只订阅内核 EventBus 一份（幂等，只接一次；B22 单订阅）
# ---------------------------------------------------------------------------
# a2a PushHub 是内核总线门面，bot.status/task.lifecycle/
# approval.changed 以 push.* 进同一总线，由 apply_kernel_event
# 转 apply_push_event。旧 attach_push_hub 队列订阅 + 消费线程
# 已删，不留第二订阅。

_attach_lock = threading.Lock()
_attached = {"kernel": False}
_attached_bus: Any = None


def attach_kernel_event_bus(
    engine: Optional[AvatarStateEngine] = None, bus: Any = None
) -> bool:
    """订阅内核 EventBus 全部事件（含 push.*）。本次新接返回 True。

    网关 lifespan 关闭会停掉内核单例，重启后 ``get_event_bus()``
    返回新实例；只记一个布尔标志会让适配层永远订在已停的旧总线
    上（PushHub 发布到新总线、头像快照纹丝不动）。故按总线实例
    身份判幂等：同一实例不重复订，换了实例必须重订。
    """
    global _attached_bus
    if bus is None:
        from src.kernels.event import get_event_bus

        bus = get_event_bus()
    with _attach_lock:
        if _attached["kernel"] and _attached_bus is bus:
            return False
        previous_bus = _attached_bus
        previous_attached = _attached["kernel"]
        _attached["kernel"] = True
        _attached_bus = bus
    try:
        from src.kernels.event import EventScope

        def _handler(event: Any) -> None:
            try:
                # 引擎单例可能被 reset（测试）；始终喂当前单例。
                apply_kernel_event(get_avatar_engine(), event)
            except Exception:  # noqa: BLE001 - 适配失败不拖垮事件发布方
                logger.warning("avatar kernel adapter failed",
                               exc_info=True)

        # scope 必须 L7：kernel 事件 scope=goal.scope（L1+），订阅默认
        # L0 时 Subscription.matches 全部过滤掉——此前适配层实际从未
        # 收到 kernel 事件（planning 等状态生产者形同未接）。
        bus.subscribe("*", _handler, scope=EventScope.L7)
    except Exception:
        # 接线失败回滚到此前状态，允许下次 ensure 重试，不假装已接。
        with _attach_lock:
            _attached_bus = previous_bus
            # 回滚到接线前的真实标志，而不是按 previous_bus 是否存在推导：
            # 标志被复位（如 reset/测试）而旧总线引用残留时，推导会把
            # 「未接」误报成「已接」，ensure 永不再重试。
            _attached["kernel"] = previous_attached
        raise
    logger.info("avatar_state adapter attached to kernel EventBus")
    return True


def ensure_adapters_attached() -> Dict[str, bool]:
    """幂等接线内核单订阅；失败记日志不抛（API 仍可读快照）。

    push_hub 键保留给既有调用方读形状：推送骑同一内核订阅，
    其接线状态即 kernel 状态，不存在第二订阅可单独失败。
    """
    result = {"kernel": False, "push_hub": False}
    try:
        result["kernel"] = attach_kernel_event_bus()
    except Exception:  # noqa: BLE001
        logger.warning("avatar kernel attach failed", exc_info=True)
    result["push_hub"] = result["kernel"]
    result["kernel_attached"] = _attached["kernel"]
    result["push_hub_attached"] = _attached["kernel"]
    return result


def adapter_status() -> Dict[str, Any]:
    return {
        "attached": dict(_attached),
        "stats": get_adapter_stats(),
        "sources": SOURCE_STATUS,
        "config": get_feature_config().to_dict(),
        "persistence": avatar_persistence_status(),
    }
