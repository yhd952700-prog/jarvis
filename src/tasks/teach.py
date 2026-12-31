"""示教模式（S3-2 TEACH 线，第三季规格第六节 八-quinquies 第 3 项）。

机主做一遍，Jarvis 记录成例程草案，确认后存为例程；首跑必审。

管线：事件源（接口）→ 录制会话（噪声过滤留痕）→ 有序事件序列落盘 →
例程草案（事件归纳为可读步骤，复用 routines 的计划步骤口径）→
机主确认 → RoutineStore.create_routine 正式例程（带 first_run_pending
标记，首跑必审，见 routines.RoutineRunner.run_once）。

与 EXEC 线的契约（写死，字段名不得更改）：桌面动作事件
    event = {kind: mouse_click|mouse_move|key_press|key_text|scroll|
             browser_navigate|browser_click|browser_type|wait,
             params: {...}, ts: ...}
EXEC 线的 DesktopController 提供 record_hook(event) 回调；本模块的
TeachRecorder.record_hook 与 TeachService.record_hook 即按此签名的
对接点。Windows 输入钩子（真机录制机主真实操作）属真机待验，本模块
只在 Linux 侧以可注入事件源（replay / 合成源）验尽管线。

纪律：
- 未确认的草案永不自动生效：草案只是草案表里的一行，只有 confirm
  才走 RoutineStore.create_routine 建正式例程。
- 纠错回路由 CORR 线另建，本模块只留衔接点（register_correction_hook /
  draft 的 correction_note 字段），不实现纠错沉淀本身。
- 键入脱敏（TEACH2 收口，定版第十三条凭据纪律）：key_text /
  browser_type 的文本参数默认全脱敏——录制入库与草案生成两层都不落
  明文，只留 {redacted, length, sha256} 完整性留痕（不存首尾字符、
  不存分片，无可还原片段）。唯一收口函数 redact_event：validate_event
  归一时调用（record_hook 与 replay/合成源都经此路），TeachStore
  .append_event 存储层再兜底一次（幂等）。键入步骤降级为「运行时由
  机主补入」形态：needs_manual_input=True 且 approval_required 强制
  True，PATCH 改草案也不许摘掉（TeachService.update_draft 按位回填）。

草案判定（filter_events 噪声过滤、summarize_events 步骤归纳、
draft_risks 风险选取序）唯一权威是 TS 核心
``sidecar/src/teach-draft.ts``（IPC ``teach.draft``，双引擎
第一百一十四批 A 真移植，旧 Python 判定已删）；本模块只做脱敏
收口、typed facts 提取与事件/文案本地回填。事件本体、键入文本、
url/label/key 原文、步骤标题不进 IPC。核心不可用即抛错
fail-closed，不编造草案。
"""

from __future__ import annotations

import hashlib
import logging
import os
import sqlite3
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from src.common.sqlite_connection import connect_sqlite
from src.tasks.routines import (
    ACTION_CREATE_PLAN,
    RoutineError,
    RoutineStore,
    get_routine_store,
    validate_plan_steps,
)

from src.common.callback_value import (
    copy_for_hook,
    hook_or_none,
    hook_or_raise,
)
from src.common.ids import prefixed_id as _new_id
from ..common.sqlite_no_mmap import apply_no_mmap
from src.common.json_codec import dumps_json as _dumps
from src.common.sqlite_store import SqliteCloseMixin
from src.common.json_codec import loads_or as _loads

logger = logging.getLogger(__name__)

TEACH_ENV_VAR = "JARVIS_TEACH_DB"

# ── 与 EXEC 线写死的事件契约 ─────────────────────────────────────
EVENT_KINDS = (
    "mouse_click", "mouse_move", "key_press", "key_text", "scroll",
    "browser_navigate", "browser_click", "browser_type", "wait",
)
_EVENT_KIND_SET = frozenset(EVENT_KINDS)

# ── 键入脱敏收口（TEACH2）──────────────────────────────────────
# 会把机主真实键入文字带进事件的 kind：文本可能含密码等凭据，明文
# 永不落盘。脱敏形态只留长度与 SHA-256（完整性留痕），不存任何可
# 还原片段（无首尾字符、无分片）。
TYPING_KINDS = frozenset({"key_text", "browser_type"})
TEXT_PARAM_KEYS = ("text", "value")


def redact_text(text: str) -> Dict[str, Any]:
    """一段键入文本 → 脱敏留痕 {redacted, length, sha256}。"""
    text = text if type(text) is str else ""
    return {
        "redacted": True,
        "length": len(text),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def is_redaction(value: Any) -> bool:
    return (
        type(value) is dict
        and value.get("redacted") is True
        and type(value.get("sha256")) is str
        and type(value.get("length")) is int
    )


def redact_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """唯一脱敏收口：键入事件的文本参数明文 → 脱敏留痕（幂等）。

    record_hook 入口（TeachService.ingest_event → validate_event）与
    replay/合成源（ReplayEventSource → validate_event）都经此函数；
    TeachStore.append_event 在存储层再调一次兜底。不存在旁路。
    非键入事件原样返回（同一对象），不受影响。
    """
    if type(event) is not dict or event.get("kind") not in TYPING_KINDS:
        return event
    params = event.get("params") or {}
    if type(params) is not dict:
        return event
    new_params = dict(params)
    changed = False
    for key in TEXT_PARAM_KEYS:
        value = new_params.get(key)
        if type(value) is str:
            new_params[key] = redact_text(value)
            changed = True
    if not changed:
        return event
    new_event = dict(event)
    new_event["params"] = new_params
    return new_event


# mouse_move 合并口径（留痕，见 filter_events 的 stats）：
# 同一串连续 mouse_move 中，相邻保留点间隔 < MOVE_MIN_INTERVAL_S 且
# 位移 < MOVE_MIN_DISTANCE_PX 的中间点丢弃；一串的最后一点永远保留。
MOVE_MIN_INTERVAL_S = 0.1
MOVE_MIN_DISTANCE_PX = 4.0

DRAFT_DRAFT = "draft"
DRAFT_CONFIRMED = "confirmed"
DRAFT_DISCARDED = "discarded"

# 纠错回路衔接点（CORR 线实现）：草案被机主改步骤/确认时回调，
# 签名 hook(draft: dict, action: str) -> None。本线只调用，不实现。
_correction_hook: Optional[Callable[[Dict[str, Any], str], None]] = None


def register_correction_hook(hook: Optional[Callable[[Dict[str, Any], str], None]]) -> None:
    # hook-check: garbage registration refused at register time
    # and must not replace the live hook.
    global _correction_hook
    _correction_hook = hook_or_raise(hook, "correction_hook")


def _notify_correction(draft: Dict[str, Any], action: str) -> None:
    hook = hook_or_none(_correction_hook)
    if hook is None:
        return
    try:
        # hook gets a copy: mutating it must not rewrite the draft
        hook(copy_for_hook(draft), action)
    except Exception as exc:  # noqa: BLE001 - 纠错衔接失败不能拖垮示教主链
        logger.warning(
            "teach correction hook failed: %s", type(exc).__name__)


def validate_event(raw: Any) -> Dict[str, Any]:
    """按 EXEC 契约校验并归一一个桌面动作事件。"""
    if type(raw) is not dict:
        raise RoutineError(422, "bad_event", "事件必须是一个对象 {kind, params, ts}")
    raw_kind = raw.get("kind")
    kind = (raw_kind if type(raw_kind) is str else "").strip()
    if kind not in _EVENT_KIND_SET:
        raise RoutineError(422, "bad_event_kind", f"不认识的事件类型：{kind!r}")
    params = raw.get("params") or {}
    if type(params) is not dict:
        raise RoutineError(422, "bad_event", "事件 params 必须是对象")
    ts = raw.get("ts")
    try:
        ts_value = float(ts) if type(ts) in (int, float, str) \
            else time.time() if ts is None else float("bad")
    except (TypeError, ValueError):
        raise RoutineError(422, "bad_event", "事件 ts 必须是时间戳数字") from None
    # 归一即脱敏：一切经 validate_event 的事件（record_hook、replay、
    # 合成源、网关喂入）键入文本在此统一收口，无旁路。
    return redact_event({"kind": kind, "params": dict(params), "ts": ts_value})


def filter_events(events: Sequence[Dict[str, Any]]) -> tuple:
    """噪声过滤：合并高频 mouse_move、合并相邻 wait。返回 (kept, stats)。

    stats 如实留痕：raw_count / kept_count / mouse_move_dropped /
    wait_merged，草案与会话元数据里都能查到，不静默丢事件。
    判定唯一权威 TS 核心 teach-draft.ts（见模块头）；此处只提取
    typed facts 并按 verdict 索引回填事件本体，wait 合并的
    seconds 数值由核心裁定、本地构造 merged 事件。
    """
    from src.dual_engine.teach_draft import judge_filter

    event_list = list(events) if type(events) in (list, tuple) else []
    verdict = judge_filter(event_list)
    if verdict.get("state") == "error":
        index = int(verdict["index"])
        if verdict["error"] == "replay_float":
            float(event_list[index]["ts"])  # 重演旧序异常（消息保真）
        elif verdict["error"] == "replay_params_dict":
            dict(event_list[index]["params"])
        elif verdict["error"] == "replay_params_get":
            event_list[index]["params"].get("x")
        else:
            event_list[index]["kind"]
        raise AssertionError("unreachable: replay must raise")
    kept: List[Dict[str, Any]] = []
    for entry in verdict["kept"]:
        event = event_list[int(entry["index"])]
        if entry["merged_from"]:
            merged = dict(event)
            merged_params = dict(event["params"])
            if entry["merged_seconds"] is not None:
                merged_params["seconds"] = float(entry["merged_seconds"])
            merged["params"] = merged_params
            kept.append(merged)
        else:
            kept.append(event)
    stats = dict(verdict["stats"])
    stats["raw_count"] = len(events)
    stats["move_min_interval_s"] = float(stats["move_min_interval_s"])
    stats["move_min_distance_px"] = float(stats["move_min_distance_px"])
    return kept, stats


# ── 事件源（可注入）─────────────────────────────────────────────

class ReplayEventSource:
    """replay / 合成事件源：把一组既定事件按序喂给录制器（测试与回放用）。

    真机事件源（EXEC 线 Windows 输入钩子）实现同一接口：可迭代产出
    契约事件，或直接调用录制器的 record_hook(event)。
    """

    def __init__(self, events: Iterable[Any]) -> None:
        self._events = [validate_event(item) for item in events]

    def __iter__(self):
        return iter(list(self._events))

    def pump_into(self, record_hook: Callable[[Dict[str, Any]], Any]) -> int:
        count = 0
        for event in self._events:
            record_hook(event)
            count += 1
        return count


# 合成源与 replay 源同形：合成事件流就是一组按契约造的事件。
SyntheticEventSource = ReplayEventSource


# ── 草案生成：事件序列 → 可读步骤 ───────────────────────────────

_KIND_LABELS = {
    "mouse_click": "点击",
    "mouse_move": "移动鼠标",
    "key_press": "按键",
    "key_text": "输入文字",
    "scroll": "滚动",
    "browser_navigate": "打开网页",
    "browser_click": "点击网页元素",
    "browser_type": "在网页里输入",
    "wait": "等待",
}

# 含键入文本 / 浏览器导航的步骤风险标 medium 并要求审批（首跑必审之外，
# 步骤级口径与 validate_plan_steps 的 approval_required 对齐）。
_RISKY_KINDS = {"key_press", "key_text", "browser_type",
                "browser_navigate"}


def summarize_events(events: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """把过滤后的事件序列归纳成 routines 计划步骤（可读、可校验）。

    连续的 key_text / browser_type 合并成一步；mouse_move 只在作为
    点击前置时并入点击步，不单独成步（纯移动不成步，计数留痕在
    filter stats 里）。每步带 source_events（事件序号范围）可回溯。

    键入步不带任何原文（TEACH2 脱敏口径）：只写总字数，what 固定为
    「在此处键入（N 字，内容已脱敏，运行时由机主补入）」，并标记
    needs_manual_input + approval_required（强制，见模块纪律）。
    入口先对每个事件再过一次 redact_event，保证即便调用方绕过
    validate_event 直接喂原始事件，草案层也绝不落明文。
    判定唯一权威 TS 核心 teach-draft.ts（见模块头）；此处只做脱敏
    收口、typed facts 提取与文案本地回填（url/label/key 原文不进 IPC）。
    """
    from src.dual_engine.teach_draft import judge_summarize

    redacted = [redact_event(e) for e in events] if type(events) in (list, tuple) else []
    verdict = judge_summarize(redacted)
    if verdict.get("state") == "error":
        if verdict["error"] == "empty_recording":
            raise RoutineError(422, "empty_recording",
                               "这段录制里没有能归纳成步骤的操作")
        if verdict["error"] == "too_many_steps":
            raise RoutineError(422, "too_many_steps",
                               "这段录制归纳出的步骤超过 50 步，先拆小再确认")
        index = int(verdict["index"])
        event = redacted[index]
        if verdict["error"] == "replay_params":
            event["params"]
        elif verdict["error"] == "replay_seq":
            int(event.get("_seq", 0))
        elif verdict["error"] == "replay_params_get":
            event["params"].get("text")
        elif verdict["error"] == "replay_marker_length":
            marker = event["params"].get(
                "text", event["params"].get("value"))
            int(marker.get("length") or 0)
        else:
            event["kind"]
        raise AssertionError("unreachable: replay must raise")
    steps: List[Dict[str, Any]] = []
    for step in verdict["steps"]:
        indices = [int(i) for i in step["event_indices"]]
        seqs = [int(redacted[i].get("_seq", 0)) for i in indices]
        step_kind = step["step_kind"]
        if step_kind == "typing":
            total_chars = int(step["total_chars"])
            label = ("在网页里输入" if step["buffer_kind"] == "browser_type"
                     else "输入文字")
            steps.append({
                "title": f"{label}（{total_chars} 字，内容已脱敏）",
                "what": f"在此处键入（{total_chars} 字，内容已脱敏，运行时由机主补入）",
                "assignee": "captain",
                "tool": "desktop",
                "risk": "medium",
                "expected_impact": "",
                "targets": [],
                "reversible": True,
                "rollback_note": "",
                "approval_required": True,
                "needs_manual_input": True, "keyboard_step": True,
                "source_events": seqs,
            })
            continue
        event = redacted[indices[0]]
        kind = event["kind"]
        params = event["params"]
        if step_kind == "navigate":
            url = str(params.get("url") or "")
            steps.append({
                "title": f"打开网页：{url[:60]}" if url else "打开网页",
                "what": f"在浏览器打开 {url}" if url else "在浏览器打开网页",
                "assignee": "captain", "tool": "desktop", "risk": "medium",
                "expected_impact": "", "targets": [url] if url else [],
                "reversible": True, "rollback_note": "",
                "approval_required": True, "source_events": seqs,
            })
        elif step_kind == "click":
            label = _KIND_LABELS[kind]
            target = str(params.get("label") or params.get("selector") or "")
            where = f"「{target}」" if target else f"（{params.get('x', '?')}, {params.get('y', '?')}）" \
                if kind == "mouse_click" else ""
            steps.append({
                "title": f"{label}{where}" if where else label,
                "what": f"{label}{where}",
                "assignee": "captain", "tool": "desktop", "risk": "low",
                "expected_impact": "", "targets": [target] if target else [],
                "reversible": True, "rollback_note": "",
                "approval_required": False, "source_events": seqs,
            })
        elif step_kind == "key":
            # controller 实际发出的形态是 params={"keys": [...]}；
            # 旧读法只看单数 key，Enter 等键读成无名步。键盘执行
            # 已入审批必批（guard.APPROVAL_REQUIRED_KINDS），回放
            # 步一律 approval_required + keyboard_step 标记，
            # 不再只对 enter/delete/backspace 要求审批。
            raw_keys = params.get("keys")
            if isinstance(raw_keys, (list, tuple)):
                key = "+".join(str(k) for k in raw_keys if str(k))
            else:
                key = str(params.get("key") or "")
            steps.append({
                "title": f"按键：{key}" if key else "按键",
                "what": f"按下 {key}" if key else "按下一个键",
                "assignee": "captain", "tool": "desktop",
                "risk": "medium",
                "expected_impact": "", "targets": [],
                "reversible": True, "rollback_note": "",
                "approval_required": True, "keyboard_step": True,
                "source_events": seqs,
            })
        elif step_kind == "scroll":
            steps.append({
                "title": "滚动页面",
                "what": f"滚动 {params.get('dy', params.get('delta', ''))}",
                "assignee": "captain", "tool": "desktop", "risk": "low",
                "expected_impact": "", "targets": [],
                "reversible": True, "rollback_note": "",
                "approval_required": False, "source_events": seqs,
            })
        elif step_kind == "wait":
            steps.append({
                "title": "等待",
                "what": f"等待 {params.get('seconds', '')} 秒",
                "assignee": "captain", "tool": "desktop", "risk": "low",
                "expected_impact": "", "targets": [],
                "reversible": True, "rollback_note": "",
                "approval_required": False, "source_events": seqs,
            })
    return steps


def draft_risks(steps: Sequence[Dict[str, Any]]) -> List[str]:
    """草案风险提示选取序：判定唯一权威 TS 核心 teach-draft.ts
    （见模块头）；标题原文不进 IPC，只传含词 outcome，文案本地回填。"""
    from src.dual_engine.teach_draft import judge_risks

    step_list = list(steps) if type(steps) in (list, tuple) else []
    verdict = judge_risks(step_list)
    if verdict.get("state") == "error":
        index = int(verdict["index"])
        step = step_list[index]
        if verdict["error"] == "replay_title_hash":
            {step.get("title", "")}  # 重演旧序异常（消息保真）
        elif verdict["error"] == "replay_title_contains":
            "输入" in step.get("title", "")
        else:
            step.get("risk")
        raise AssertionError("unreachable: replay must raise")
    texts = {
        "typing": "含键入文本（已脱敏）：录制内容不落明文，重放时须由机主在运行时补入原文",
        "navigate": "含浏览器导航：重放时会打开录制时访问的网址",
        "approval": "含需审批步骤：执行到时仍按步骤审批口径弹卡",
        "first_run": "示教例程首跑必审：第一次运行须机主批准，之后按例程常规口径",
    }
    return [texts[code] for code in verdict["risk_codes"]]


def _carry_step_extras(validated: List[Dict[str, Any]],
                       originals: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """validate_plan_steps 只保留固定字段，会丢掉步骤扩展位；按位回填。

    回填 source_events（回溯）、needs_manual_input（键入步标记）与
    keyboard_step（按键步标记）；凡带后两类标记的步，
    approval_required 强制 True——校验归一或外部改步都不许把
    键盘步的审批摘掉（回放执行必批）。
    """
    for step, original in zip(validated, originals):
        if "source_events" in original:
            step["source_events"] = original.get("source_events", [])
        if original.get("needs_manual_input"):
            step["needs_manual_input"] = True
            step["approval_required"] = True
        if original.get("keyboard_step"):
            step["keyboard_step"] = True
            step["approval_required"] = True
    return validated


# ── 存储：录制会话 + 草案（与 routines 同库不同表，草案不进例程表）──

_SCHEMA = """
CREATE TABLE IF NOT EXISTS teach_sessions (
    session_id   TEXT PRIMARY KEY,
    owner_account_id TEXT NOT NULL DEFAULT '',
    name         TEXT NOT NULL DEFAULT '',
    note         TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'recording',
    started_at   REAL NOT NULL,
    stopped_at   REAL,
    raw_count    INTEGER NOT NULL DEFAULT 0,
    event_count  INTEGER NOT NULL DEFAULT 0,
    filter_json  TEXT NOT NULL DEFAULT '{}',
    draft_id     TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS teach_events (
    session_id TEXT NOT NULL,
    seq        INTEGER NOT NULL,
    kind       TEXT NOT NULL,
    params_json TEXT NOT NULL DEFAULT '{}',
    ts         REAL NOT NULL,
    PRIMARY KEY (session_id, seq)
);
CREATE TABLE IF NOT EXISTS teach_drafts (
    draft_id     TEXT PRIMARY KEY,
    session_id   TEXT NOT NULL DEFAULT '',
    owner_account_id TEXT NOT NULL DEFAULT '',
    name         TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'draft',
    steps_json   TEXT NOT NULL DEFAULT '[]',
    risks_json   TEXT NOT NULL DEFAULT '[]',
    suggested_trigger TEXT NOT NULL DEFAULT 'manual',
    routine_id   TEXT NOT NULL DEFAULT '',
    correction_note TEXT NOT NULL DEFAULT '',
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL
);
"""


def default_teach_db() -> str:
    override = os.environ.get(TEACH_ENV_VAR)
    if override:
        return override
    from src.tasks.routines import default_routines_db

    base = default_routines_db()
    return os.path.join(os.path.dirname(os.path.abspath(base)), "teach.db")


class TeachStore(SqliteCloseMixin):
    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(db_path or default_teach_db())
        directory = os.path.dirname(os.path.abspath(self._db_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=10000")
        with self._lock:
            self._conn.executescript(_SCHEMA)
            self._conn.commit()

    # 会话
    def create_session(self, *, owner_account_id: str, name: str, note: str = "") -> Dict[str, Any]:
        session_id = _new_id("teach")
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO teach_sessions(session_id, owner_account_id, name, note,"
                " status, started_at) VALUES(?,?,?,?,'recording',?)",
                (session_id, owner_account_id, name, note, now),
            )
            self._conn.commit()
        return self.get_session(session_id) or {}

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM teach_sessions WHERE session_id=?", (session_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["filter"] = _loads(item.pop("filter_json"), {})
        return item

    def list_sessions(self, *, owner_account_id: str,
                      status: Optional[str] = None) -> List[Dict[str, Any]]:
        """按 owner 列录制会话（新→旧）；status 过滤可选。

        fe30/console：DesktopController record_hook 接线按 owner 查
        进行中录制用——事件落库共享，跨 TeachService 实例可见。
        """
        sql = "SELECT * FROM teach_sessions WHERE owner_account_id=?"
        params: List[Any] = [owner_account_id]
        if status is not None:
            sql += " AND status=?"
            params.append(status)
        sql += " ORDER BY started_at DESC, session_id DESC"
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["filter"] = _loads(item.pop("filter_json"), {})
            items.append(item)
        return items

    def update_session(self, session_id: str, **fields: Any) -> Dict[str, Any]:
        allowed = {"name", "note", "status", "stopped_at", "raw_count",
                   "event_count", "filter_json", "draft_id"}
        sets, params = [], []
        for key, value in fields.items():
            if key in allowed:
                sets.append(f"{key}=?")
                params.append(value)
        if not sets:
            return self.get_session(session_id) or {}
        params.append(session_id)
        with self._lock:
            cursor = self._conn.execute(
                f"UPDATE teach_sessions SET {', '.join(sets)} WHERE session_id=?", params
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "session_not_found", f"录制会话不存在：{session_id}")
            self._conn.commit()
        return self.get_session(session_id) or {}

    def append_event(self, session_id: str, event: Dict[str, Any]) -> int:
        # 存储层兜底：即便有调用方绕过 validate_event 直接写库，
        # 键入明文也落不进 teach_events（redact_event 幂等）。
        event = redact_event(event)
        with self._lock:
            row = self._conn.execute(
                "SELECT COALESCE(MAX(seq), -1) AS m FROM teach_events WHERE session_id=?",
                (session_id,),
            ).fetchone()
            seq = int(row["m"]) + 1
            self._conn.execute(
                "INSERT INTO teach_events(session_id, seq, kind, params_json, ts)"
                " VALUES(?,?,?,?,?)",
                (session_id, seq, event["kind"], _dumps(event["params"]), float(event["ts"])),
            )
            self._conn.commit()
        return seq

    def list_events(self, session_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM teach_events WHERE session_id=? ORDER BY seq ASC",
                (session_id,),
            ).fetchall()
        return [
            {"kind": row["kind"], "params": _loads(row["params_json"], {}),
             "ts": row["ts"], "_seq": row["seq"]}
            for row in rows
        ]

    # 草案
    def create_draft(self, *, session_id: str, owner_account_id: str, name: str,
                     steps: Sequence[Dict[str, Any]], risks: Sequence[str],
                     suggested_trigger: str = "manual") -> Dict[str, Any]:
        draft_id = _new_id("tdraft")
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO teach_drafts(draft_id, session_id, owner_account_id, name,"
                " status, steps_json, risks_json, suggested_trigger, created_at, updated_at)"
                " VALUES(?,?,?,?,'draft',?,?,?,?,?)",
                (draft_id, session_id, owner_account_id, name,
                 _dumps(list(steps)), _dumps(list(risks)), suggested_trigger, now, now),
            )
            self._conn.commit()
        return self.get_draft(draft_id) or {}

    def get_draft(self, draft_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM teach_drafts WHERE draft_id=?", (draft_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["steps"] = _loads(item.pop("steps_json"), [])
        item["risks"] = _loads(item.pop("risks_json"), [])
        return item

    def list_drafts(self, *, owners: Optional[Sequence[str]] = None,
                    limit: int = 100) -> List[Dict[str, Any]]:
        clauses, params = [], []
        if owners is not None:
            if not owners:
                return []
            clauses.append("owner_account_id IN (%s)" % ", ".join("?" for _ in owners))
            params.extend(owners)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM teach_drafts" + where
                + " ORDER BY created_at DESC LIMIT ?", params,
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["steps"] = _loads(item.pop("steps_json"), [])
            item["risks"] = _loads(item.pop("risks_json"), [])
            items.append(item)
        return items

    def update_draft(self, draft_id: str, **fields: Any) -> Dict[str, Any]:
        allowed = {"name", "status", "steps_json", "risks_json",
                   "suggested_trigger", "routine_id", "correction_note"}
        sets, params = ["updated_at=?"], [time.time()]
        for key, value in fields.items():
            if key in allowed:
                sets.append(f"{key}=?")
                params.append(value)
        params.append(draft_id)
        with self._lock:
            cursor = self._conn.execute(
                f"UPDATE teach_drafts SET {', '.join(sets)} WHERE draft_id=?", params
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "draft_not_found", f"例程草案不存在：{draft_id}")
            self._conn.commit()
        return self.get_draft(draft_id) or {}


def migrate_redact_legacy_events(store: "TeachStore") -> Dict[str, int]:
    """存量迁移兜底：把 teach_events 里可能存在的键入明文行就地脱敏，
    并按脱敏后的事件序列重生成受影响会话的未确认草案步骤/风险。

    产品口径是入库即脱敏（validate_event + append_event 双层收口），
    本函数只处理 TEACH2 之前版本写下的一次性存量，不构成明文路径。
    """
    redacted_rows = 0
    affected_sessions = set()
    with store._lock:
        rows = store._conn.execute(
            "SELECT session_id, seq, kind, params_json FROM teach_events"
        ).fetchall()
        for row in rows:
            if row["kind"] not in TYPING_KINDS:
                continue
            params = _loads(row["params_json"], {})
            new_params = redact_event(
                {"kind": row["kind"], "params": params, "ts": 0}
            )["params"]
            if new_params != params:
                store._conn.execute(
                    "UPDATE teach_events SET params_json=? WHERE session_id=? AND seq=?",
                    (_dumps(new_params), row["session_id"], row["seq"]),
                )
                redacted_rows += 1
                affected_sessions.add(row["session_id"])
        store._conn.commit()
    drafts_regenerated = 0
    if affected_sessions:
        for draft in store.list_drafts(limit=100000):
            if draft.get("status") != DRAFT_DRAFT:
                continue
            if draft.get("session_id") not in affected_sessions:
                continue
            kept, _stats = filter_events(store.list_events(draft["session_id"]))
            try:
                new_steps = summarize_events(kept)
            except RoutineError:
                continue
            validated = _carry_step_extras(validate_plan_steps(new_steps), new_steps)
            store.update_draft(
                draft["draft_id"],
                steps_json=_dumps(validated),
                risks_json=_dumps(draft_risks(validated)),
            )
            drafts_regenerated += 1
    return {"events_redacted": redacted_rows, "drafts_regenerated": drafts_regenerated}


# ── 服务层：录制会话 + 草案确认 ─────────────────────────────────

class TeachRecorder:
    """一次录制的活对象；record_hook 即 EXEC DesktopController 的对接点。"""

    def __init__(self, service: "TeachService", session_id: str) -> None:
        self._service = service
        self.session_id = session_id
        self.raw_events: List[Dict[str, Any]] = []

    def record_hook(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """EXEC 契约回调：DesktopController 每产生一个桌面动作事件调一次。"""
        return self._service.ingest_event(self.session_id, event)


class TeachService:
    def __init__(self, store: Optional[TeachStore] = None,
                 routine_store: Optional[RoutineStore] = None) -> None:
        self.store = store or TeachStore()
        self.routine_store = routine_store or get_routine_store()
        self._recorders: Dict[str, TeachRecorder] = {}

    # 录制
    def start_recording(self, *, owner_account_id: str, name: str = "",
                        note: str = "",
                        source: Optional[Any] = None) -> Dict[str, Any]:
        session = self.store.create_session(
            owner_account_id=owner_account_id, name=name.strip(), note=note.strip()
        )
        recorder = TeachRecorder(self, session["session_id"])
        self._recorders[session["session_id"]] = recorder
        if source is not None:
            pump = getattr(source, "pump_into", None)
            if callable(pump):
                pump(recorder.record_hook)
            else:
                for event in source:
                    recorder.record_hook(event)
        return session

    def recorder_for(self, session_id: str) -> TeachRecorder:
        recorder = self._recorders.get(session_id)
        if recorder is None:
            session = self.store.get_session(session_id)
            if session is None:
                raise RoutineError(404, "session_not_found", f"录制会话不存在：{session_id}")
            recorder = TeachRecorder(self, session_id)
            self._recorders[session_id] = recorder
        return recorder

    def record_hook(self, session_id: str, event: Dict[str, Any]) -> Dict[str, Any]:
        """服务级 record_hook（与 TeachRecorder.record_hook 同签名口径）。"""
        return self.recorder_for(session_id).record_hook(event)

    def active_recording(self, owner_account_id: str) -> Optional[Dict[str, Any]]:
        """owner 最新进行中录制；无则 None（不造假会话）。"""
        owner = str(owner_account_id or "").strip()
        if not owner:
            return None
        sessions = self.store.list_sessions(
            owner_account_id=owner, status="recording")
        return sessions[0] if sessions else None

    def record_hook_for_owner(
            self, owner_account_id: str) -> Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """给 DesktopController 的 record_hook：事件喂 owner 进行中录制。

        fe30/console 接线：此前 controller 契约在位但生产
        DesktopSessionService 建 controller 未传 record_hook，钩子
        在服务层断线。无进行中录制时如实丢弃返回 None（不造事件、
        不拖垮桌面动作）；录制中途停止后下个事件自动不再喂入。
        机主真实输入钩子（Windows 真机）仍待真机，本钩子只接
        桌面会话已执行动作这一事件源，不冒充真机录制。
        """
        owner = str(owner_account_id or "").strip()

        def _hook(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            if not owner:
                return None
            session = self.active_recording(owner)
            if session is None:
                return None
            try:
                return self.ingest_event(session["session_id"], event)
            except RoutineError:
                logger.warning(
                    "teach record_hook ingest failed session=%s",
                    session.get("session_id"), exc_info=True)
                return None

        return _hook

    def ingest_event(self, session_id: str, raw_event: Any) -> Dict[str, Any]:
        session = self.store.get_session(session_id)
        if session is None:
            raise RoutineError(404, "session_not_found", f"录制会话不存在：{session_id}")
        if session["status"] != "recording":
            raise RoutineError(409, "session_not_recording", "这次录制已经停了，不能再喂事件")
        event = validate_event(raw_event)
        seq = self.store.append_event(session_id, event)
        recorder = self._recorders.get(session_id)
        if recorder is not None:
            recorder.raw_events.append(event)
        return {"session_id": session_id, "seq": seq, "event": event}

    def stop_recording(self, session_id: str, *, name: str = "") -> Dict[str, Any]:
        """停止录制：过滤噪声 → 落盘统计 → 生成例程草案。"""
        session = self.store.get_session(session_id)
        if session is None:
            raise RoutineError(404, "session_not_found", f"录制会话不存在：{session_id}")
        if session["status"] != "recording":
            raise RoutineError(409, "session_not_recording", "这次录制已经停过了")
        events = self.store.list_events(session_id)
        kept, stats = filter_events(events)
        draft_name = (name or session.get("name") or "").strip() or "示教例程"
        steps = summarize_events(kept)
        validated = _carry_step_extras(validate_plan_steps(steps), steps)
        draft = self.store.create_draft(
            session_id=session_id,
            owner_account_id=str(session.get("owner_account_id") or ""),
            name=draft_name,
            steps=validated,
            risks=draft_risks(validated),
            suggested_trigger="manual",
        )
        updated = self.store.update_session(
            session_id, status="stopped", stopped_at=time.time(),
            raw_count=stats["raw_count"], event_count=stats["kept_count"],
            filter_json=_dumps(stats), draft_id=draft["draft_id"],
        )
        return {"session": updated, "draft": draft, "filter": stats}

    # 草案
    def list_drafts(self, *, owners: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
        return self.store.list_drafts(owners=owners)

    def get_draft(self, draft_id: str) -> Dict[str, Any]:
        draft = self.store.get_draft(draft_id)
        if draft is None:
            raise RoutineError(404, "draft_not_found", f"例程草案不存在：{draft_id}")
        return draft

    def update_draft(self, draft_id: str, *, name: Optional[str] = None,
                     steps: Optional[Sequence[Dict[str, Any]]] = None,
                     correction_note: Optional[str] = None) -> Dict[str, Any]:
        draft = self.get_draft(draft_id)
        if draft["status"] != DRAFT_DRAFT:
            raise RoutineError(409, "draft_closed", "草案已确认或已丢弃，不能再改")
        fields: Dict[str, Any] = {}
        if name is not None:
            fields["name"] = name.strip()
        if steps is not None:
            new_steps = list(steps)
            validated = _carry_step_extras(validate_plan_steps(new_steps), new_steps)
            # 键盘步（键入/按键）的标记与 approval_required 不许被
            # PATCH 摘掉：既有草案中标记过的步按位强制回填。
            # 按身份回填而非按位：插入/重排/删前置步不许让键盘步
            # 标记错位丢失（按位回填时插入一步即可摘掉审批）。
            # 身份键 source_events，次选 (title, what)；身份全被
            # 摘掉时按计数 fail-closed 保留标记数（宁可多批）。
            old_steps = draft.get("steps") or []
            marked = [o for o in old_steps
                      if o.get("needs_manual_input")
                      or o.get("keyboard_step")]
            used = set()
            for old in marked:
                target = None
                for idx, step in enumerate(validated):
                    if idx in used:
                        continue
                    if old.get("source_events") and \
                            step.get("source_events") == \
                            old.get("source_events"):
                        target = idx
                        break
                if target is None:
                    for idx, step in enumerate(validated):
                        if idx in used:
                            continue
                        if (step.get("title"), step.get("what")) == \
                                (old.get("title"), old.get("what")):
                            target = idx
                            break
                if target is None:
                    for idx in range(len(validated)):
                        if idx not in used:
                            target = idx
                            break
                if target is None:
                    continue
                used.add(target)
                if old.get("needs_manual_input"):
                    validated[target]["needs_manual_input"] = True
                validated[target]["keyboard_step"] = True
                validated[target]["approval_required"] = True
            fields["steps_json"] = _dumps(validated)
        if correction_note is not None:
            # 纠错衔接点：机主改草案时留下的纠正说明，CORR 线消费。
            fields["correction_note"] = correction_note.strip()
        updated = self.store.update_draft(draft_id, **fields)
        _notify_correction(updated, "draft_updated")
        return updated

    def discard_draft(self, draft_id: str) -> Dict[str, Any]:
        draft = self.get_draft(draft_id)
        if draft["status"] == DRAFT_CONFIRMED:
            raise RoutineError(409, "draft_confirmed", "草案已确认成例程，不能丢弃草案本身")
        updated = self.store.update_draft(draft_id, status=DRAFT_DISCARDED)
        _notify_correction(updated, "draft_discarded")
        return updated

    def confirm_draft(self, draft_id: str, *, owner_account_id: str,
                      trigger_type: str = "schedule", schedule: str = "0 9 * * *",
                      timezone_name: str = "Asia/Shanghai",
                      space_id: Optional[str] = None) -> Dict[str, Any]:
        """机主确认：草案 → 正式例程（走 RoutineStore 既有路径）。

        生成的例程是 create_plan 动作：例程到点只建草稿计划等机主批，
        「例程批了不等于步骤批了」；且带 first_run_pending 标记，
        首跑必审（RoutineRunner.run_once 未获首跑批准时只记待审记录）。
        """
        draft = self.get_draft(draft_id)
        if draft["status"] == DRAFT_CONFIRMED:
            raise RoutineError(409, "draft_confirmed", "这份草案已经确认成例程了")
        if draft["status"] != DRAFT_DRAFT:
            raise RoutineError(409, "draft_closed", "草案已丢弃，不能确认")
        raw_steps = draft.get("steps") or []
        steps = _carry_step_extras(validate_plan_steps(raw_steps), raw_steps)
        routine = self.routine_store.create_routine(
            name=draft["name"],
            owner_account_id=owner_account_id,
            created_by=owner_account_id,
            trigger_type=trigger_type,
            schedule=schedule if trigger_type == "schedule" else "",
            timezone_name=timezone_name,
            action_kind=ACTION_CREATE_PLAN,
            action_text="",
            plan_title=draft["name"],
            plan_goal="示教模式录制生成的例程草案，机主已确认。",
            plan_steps=steps,
            first_run_pending=True,
            source="teach",
            space_id=space_id,
        )
        updated = self.store.update_draft(
            draft_id, status=DRAFT_CONFIRMED, routine_id=routine["routine_id"]
        )
        _notify_correction(updated, "draft_confirmed")
        return {"draft": updated, "routine": routine}
