"""Key 级限权与限额数据面（S3-3 A1）+ Key 状态聚合。

定位
----
* 一把 Key = 一条 ``ai_model_configs`` 记录（``config_id``）。本模块只存
  **限额元数据**（允许模型范围、周期花费上限、状态），永不存 Key 本身。
* 用量按 Key 归集在 ``src/gateway/account_usage.py`` 的账本里
  （``key_id`` 列 = ``config_id``）；本模块通过它算周期花费，
  价格口径与账本一致：未定价模型成本为 ``None``（unknown），**绝不记 0**。
* 路由选 Key 时的强制校验入口是 :func:`evaluate_key`：
  已吊销 / 模型超范围 / 周期花费达上限 → 返回拦截原因（带稳定 code）；
  达上限时把状态落成 ``limit_exceeded`` 并写审计，**不自动充值、不自动恢复**，
  只能由管理者改限额或显式恢复状态。
* 未定价导致成本未知时，花费上限**无法判定**：按既有预算护栏口径
  （``BUDGET_GUARD_NOTE``）不拦截，但在状态面如实标注
  ``spend_pricing_status="unknown"``，不假装已受控。

存储：Model Hub catalogue DB（``model_hub.db``）的 ``key_limits``
表（B23 非凭证存储合并；原独立 ``key_limits.sqlite3`` 只作一次性
迁移源、不再写）。可用 ``JARVIS_KEY_LIMITS_DB`` 显式覆盖落点
（测试隔离）。只存 config_id 与限额数字，没有任何凭据材料，
因此可以随普通数据备份走。
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from typing import Any, Dict, List, Optional

from src.common.sqlite_connection import connect_sqlite
from src.common.data_paths import data_store_path
from src.common.sqlite_no_mmap import apply_no_mmap
from src._time import utc_now_iso as _now_iso
from src.common.singleton import LazySingleton
from src.common.bool_value import parse_bool
from src.common.principal_names import principal_or_none
from src.common.key_value import (
    judged_allowed_models,
    judged_config_id,
    judged_key_reason,
    judged_key_status,
    judged_period_days,
    judged_spend_cap,
)

logger = logging.getLogger(__name__)

ENV_DB = "JARVIS_KEY_LIMITS_DB"

STATUS_ACTIVE = "active"
STATUS_LIMIT_EXCEEDED = "limit_exceeded"
STATUS_REVOKED = "revoked"
_KEY_STATUSES = {STATUS_ACTIVE, STATUS_LIMIT_EXCEEDED, STATUS_REVOKED}

CODE_REVOKED = "KEY_REVOKED"
CODE_OUT_OF_SCOPE = "KEY_MODEL_OUT_OF_SCOPE"
CODE_LIMIT_EXCEEDED = "KEY_SPEND_LIMIT_EXCEEDED"
#: 双引擎第三十八批 A：有限额行但 TS 判定核心不可用时的 fail-closed
#: 拦截码。两调用方（model_config/model_router）异常即放行，故核心
#: 不可用必须以拦截 dict 返回，不能抛错被吞成放行。
CODE_EVALUATION_UNAVAILABLE = "KEY_LIMIT_EVALUATION_UNAVAILABLE"

DEFAULT_PERIOD_DAYS = 30

_SCHEMA = """
CREATE TABLE IF NOT EXISTS key_limits (
    config_id      TEXT PRIMARY KEY,
    allowed_models TEXT,
    period_days    INTEGER NOT NULL DEFAULT 30,
    spend_cap      REAL,
    status         TEXT NOT NULL DEFAULT 'active',
    status_reason  TEXT NOT NULL DEFAULT '',
    updated_at     TEXT NOT NULL DEFAULT '',
    updated_by     TEXT NOT NULL DEFAULT ''
)
"""


def _audit(action: str, actor: str, config_id: str, outcome: str, **fields: Any) -> None:
    """审计只记元数据（config_id / 状态 / 限额数字），绝不带 Key 材料。

    写失败不静默：记 ERROR 日志（与网关探针审计同一口径）。
    """
    try:
        from src.ai.audit import emit

        emit(
            action,
            module="src.ai.key_limits",
            outcome=outcome,
            actor=principal_or_none(actor) or "",  # principal-check-c
            model_config_id=judged_config_id(config_id) or "",
            **fields,
        )
    except Exception as exc:  # noqa: BLE001 - 审计失败要留痕，但不能阻断主链路
        logger.error(
            "key-limit audit emit failed action=%s config=%s: %s",
            action,
            judged_config_id(config_id) or "",
            exc,
            exc_info=True,
        )


def _cap_or_none(value: Any) -> Optional[float]:
    return judged_spend_cap(value)


def _period_or_none(value: Any) -> Optional[int]:
    return judged_period_days(value)


def _allowed_or_none(value: Any) -> Optional[List[str]]:
    return judged_allowed_models(value)


class KeyLimitStore:
    """限额表读写（线程安全、单文件 SQLite）。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        # B23：默认落 Model Hub DB（与 catalogue 同库）；显式
        # db_path / JARVIS_KEY_LIMITS_DB 仍可覆盖（测试隔离），
        # 覆盖时不迁旧库（除非 JARVIS_KEY_LIMITS_LEGACY_DB 明示）。
        if db_path is not None and type(db_path) is not str:
            raise ValueError("key limits db path shape invalid")
        explicit = db_path or os.environ.get(ENV_DB, "").strip() or None
        if explicit:
            if len(explicit) > 4096 or "\x00" in explicit:
                raise ValueError("key limits db path shape invalid")
            self._db_path = explicit
            self._legacy_db = os.environ.get(
                "JARVIS_KEY_LIMITS_LEGACY_DB", "").strip() or None
        else:
            from src.model_hub.store import default_db_path

            self._db_path = str(default_db_path())
            self._legacy_db = os.environ.get(
                "JARVIS_KEY_LIMITS_LEGACY_DB", "").strip() or str(
                data_store_path("key_limits.sqlite3"))
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

    def _connect(self) -> sqlite3.Connection:
        with self._lock:
            if self._conn is None:
                parent = os.path.dirname(os.path.abspath(self._db_path))
                os.makedirs(parent, exist_ok=True)
                conn = connect_sqlite(str(self._db_path), check_same_thread=False, timeout=5.0)
                conn.row_factory = sqlite3.Row
                apply_no_mmap(conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
                conn.execute("PRAGMA secure_delete=ON")
                conn.executescript(_SCHEMA)
                conn.commit()
                self._migrate_legacy(conn)
                self._conn = conn
            return self._conn

    def _migrate_legacy(self, conn: sqlite3.Connection) -> None:
        """旧独立 key_limits.sqlite3 一次性迁入 Hub DB（B23）：
        INSERT OR IGNORE 幂等，旧文件保留不删、不再写；已迁行
        以 Hub DB 为准。旧库缺失/损坏只记日志不带崩限额面。"""
        legacy = self._legacy_db
        if not legacy or os.path.abspath(legacy) == os.path.abspath(
                self._db_path) or not os.path.isfile(legacy):
            return
        try:
            from urllib.parse import quote as _q
            src = sqlite3.connect(
                f"file:{_q(legacy)}?mode=ro", uri=True)
            try:
                rows = src.execute(
                    "SELECT config_id, allowed_models, period_days,"
                    " spend_cap, status, status_reason, updated_at,"
                    " updated_by FROM key_limits").fetchall()
            finally:
                src.close()
        except sqlite3.Error:
            logger.warning("legacy key_limits db unreadable",
                           exc_info=True)
            return
        clean_rows = []
        for row in rows[:10000]:
            cid = judged_config_id(row[0])
            status = judged_key_status(row[4])
            reason = judged_key_reason(row[5])
            if cid is None or status is None or reason is None:
                continue
            if row[1]:
                try:
                    parsed = json.loads(row[1]) \
                        if type(row[1]) is str and len(row[1]) <= 65536 \
                        else None
                except ValueError:
                    parsed = None
                if judged_allowed_models(parsed) is None:
                    continue
            if row[3] is not None and judged_spend_cap(row[3]) is None:
                continue
            clean_rows.append((cid, row[1], row[2], row[3], status,
                               reason,
                               row[6] if type(row[6]) is str
                               and len(row[6]) <= 64 else "",
                               principal_or_none(row[7]) or ""))
        rows = clean_rows
        if rows:
            conn.executemany(
                "INSERT OR IGNORE INTO key_limits (config_id,"
                " allowed_models, period_days, spend_cap, status,"
                " status_reason, updated_at, updated_by)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
            conn.commit()

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        # Stored/legacy bad rows fail closed, never crash (both
        # routing callers allow on exception) and never read as
        # unrestricted: corrupt scope JSON used to become
        # allowed=None, a garbage cap crashed get(), a garbage
        # status judged as non-revoked in the TS core.
        invalid_fields: List[str] = []
        allowed: Optional[List[str]] = None
        raw = row["allowed_models"]
        if raw:
            try:
                parsed = json.loads(raw)
            except (TypeError, ValueError):
                parsed = None
            cleaned = _allowed_or_none(parsed)
            if cleaned is None:
                invalid_fields.append("allowed_models")
            else:
                allowed = cleaned or None
        period = _period_or_none(row["period_days"])
        if period is None:
            invalid_fields.append("period_days")
            period = DEFAULT_PERIOD_DAYS
        cap = None
        if row["spend_cap"] is not None:
            cap = _cap_or_none(row["spend_cap"])
            if cap is None:
                invalid_fields.append("spend_cap")
        status = judged_key_status(row["status"])
        if status is None:
            invalid_fields.append("status")
            status = STATUS_ACTIVE
        cid = judged_config_id(row["config_id"])
        if cid is None:
            invalid_fields.append("config_id")
            cid = ""
        reason = judged_key_reason(row["status_reason"])
        if reason is None:
            invalid_fields.append("status_reason")
            reason = ""
        updated = row["updated_at"]
        if type(updated) is not str or len(updated) > 64:
            if updated not in (None, ""):
                invalid_fields.append("updated_at")
            updated = ""
        return {
            "config_id": cid,
            "allowed_models": allowed,
            "period_days": period,
            "spend_cap": cap,
            "status": status,
            "invalid": bool(invalid_fields),
            "invalid_fields": invalid_fields,
            "status_reason": reason,
            "updated_at": updated,
            "updated_by": principal_or_none(row["updated_by"]) or "",
        }

    def get(self, config_id: str) -> Optional[Dict[str, Any]]:
        cid = judged_config_id(config_id)
        if cid is None:
            return None
        with self._lock:
            conn = self._connect()
            row = conn.execute(
                "SELECT * FROM key_limits WHERE config_id = ?", (cid,)
            ).fetchone()
        return self._row_to_dict(row)

    def set_limits(
        self,
        config_id: str,
        *,
        allowed_models: Optional[List[str]] = None,
        period_days: Optional[int] = None,
        spend_cap: Optional[float] = None,
        actor: str = "",
    ) -> Dict[str, Any]:
        """设置/更新限额。传 ``None`` 的字段保留原值（首次则用默认）。

        ``allowed_models`` 传空列表 = 清空范围限制（存 NULL = 不限范围）。
        """
        cid = judged_config_id(config_id)
        if cid is None:
            raise ValueError("config_id 不能为空")
        current = self.get(cid) or {
            "allowed_models": None,
            "period_days": DEFAULT_PERIOD_DAYS,
            "spend_cap": None,
            "status": STATUS_ACTIVE,
            "status_reason": "",
            "invalid": False,
        }
        if current.get("invalid") and (
                allowed_models is None or spend_cap is None):
            # Repairing a corrupt row by partial update would
            # silently drop the unreadable scope/cap to
            # unrestricted; the manager must restate both.
            raise ValueError(
                "这把 Key 的限额记录已损坏，重新设置时必须同时"
                "给出可用模型范围与花费上限")
        new_allowed = current["allowed_models"]
        if allowed_models is not None:
            cleaned = _allowed_or_none(allowed_models)
            if cleaned is None:
                raise ValueError("可用模型范围必须是模型名列表")
            new_allowed = cleaned or None
        new_period = current["period_days"]
        if period_days is not None:
            parsed_period = _period_or_none(period_days)
            if parsed_period is None:
                raise ValueError("统计周期必须在 1-366 天之间")
            new_period = parsed_period
        new_cap = current["spend_cap"]
        if spend_cap is not None:
            # Bool is not money (True stored as a 1.0 cap);
            # NaN穿过负数检查且 SQLite 存 NaN 变 NULL=不限，
            # Inf 等于无限上限。不限用 None 显式表达。
            parsed_cap = _cap_or_none(spend_cap)
            if parsed_cap is None:
                raise ValueError(
                    "花费上限必须是有限的非负数字，不限请传空")
            new_cap = parsed_cap
        # 管理者显式改限额后，若原状态是"达上限停用"，先回到 active：
        # 下一次路由评估若仍超限会再次停用并审计。
        new_status = current["status"]
        new_reason = current["status_reason"]
        if new_status == STATUS_LIMIT_EXCEEDED:
            new_status = STATUS_ACTIVE
            new_reason = ""
        with self._lock:
            conn = self._connect()
            with conn:
                conn.execute(
                    "INSERT INTO key_limits (config_id, allowed_models, period_days,"
                    " spend_cap, status, status_reason, updated_at, updated_by)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(config_id) DO UPDATE SET"
                    " allowed_models=excluded.allowed_models,"
                    " period_days=excluded.period_days,"
                    " spend_cap=excluded.spend_cap,"
                    " status=excluded.status,"
                    " status_reason=excluded.status_reason,"
                    " updated_at=excluded.updated_at,"
                    " updated_by=excluded.updated_by",
                    (
                        cid,
                        json.dumps(new_allowed) if new_allowed else None,
                        new_period,
                        new_cap,
                        new_status,
                        new_reason,
                        _now_iso(),
                        principal_or_none(actor) or "",
                    ),
                )
        _audit(
            "ai.key_limit.set",
            actor,
            cid,
            "success",
            period_days=new_period,
            spend_cap=new_cap,
            allowed_models=new_allowed or [],
        )
        return self.get(cid) or {}

    def set_status(
        self,
        config_id: str,
        status: str,
        *,
        reason: str = "",
        actor: str = "",
    ) -> Dict[str, Any]:
        cid = judged_config_id(config_id)
        if cid is None:
            raise ValueError("config_id 不能为空")
        status = judged_key_status(status)
        if status is None:
            raise ValueError("未知 Key 状态")
        reason = judged_key_reason(reason)
        if reason is None:
            raise ValueError("状态原因形状无效")
        current = self.get(cid)
        with self._lock:
            conn = self._connect()
            with conn:
                if current is None:
                    conn.execute(
                        "INSERT INTO key_limits (config_id, allowed_models,"
                        " period_days, spend_cap, status, status_reason,"
                        " updated_at, updated_by) VALUES (?, NULL, ?, NULL, ?, ?, ?, ?)",
                        (
                            cid,
                            DEFAULT_PERIOD_DAYS,
                            status,
                            reason,
                            _now_iso(),
                            principal_or_none(actor) or "",
                        ),
                    )
                else:
                    conn.execute(
                        "UPDATE key_limits SET status = ?, status_reason = ?,"
                        " updated_at = ?, updated_by = ? WHERE config_id = ?",
                        (
                            status,
                            reason,
                            _now_iso(),
                            principal_or_none(actor) or "",
                            cid,
                        ),
                    )
        _audit(
            "ai.key_limit.status",
            actor,
            cid,
            "success" if status == STATUS_ACTIVE else "failure",
            status=status,
            reason=reason,
        )
        return self.get(cid) or {}


_store_singleton: LazySingleton[KeyLimitStore] = LazySingleton(
    lambda: KeyLimitStore())


def get_key_limit_store() -> KeyLimitStore:
    return _store_singleton.get()


def reset_key_limit_store() -> None:
    _store_singleton.reset()


# --------------------------------------------------------------------------- #
# 按 Key 归集的花费（账本维度）
# --------------------------------------------------------------------------- #


def key_spend(config_id: str, *, days: Optional[int] = None) -> Dict[str, Any]:
    """某把 Key 在窗口内的花费汇总（账本 ``key_id`` 维度）。

    成本口径与账本一致：未定价模型 ``cost=None`` 且
    ``pricing_status="unknown"``，绝不按 0 元汇报。
    """
    from src.common.spend_value import spend_id_or_none
    from src.gateway.account_usage import key_usage_summary

    # spend-check-b: a container id never stringifies (secret
    # included) into the ledger lookup; garbage reads empty.
    return key_usage_summary(spend_id_or_none(config_id) or "",
                             days=days)


# --------------------------------------------------------------------------- #
# 路由选 Key 时的强制校验
# --------------------------------------------------------------------------- #


def evaluate_key(
    config_id: str,
    model_name: str,
    *,
    store: Optional[KeyLimitStore] = None,
) -> Optional[Dict[str, Any]]:
    """校验这把 Key 此刻能否用于 ``model_name``。

    返回 ``None`` = 放行；返回 dict = 拦截，含稳定 ``code`` 与可直接展示的
    中文 ``detail``。没有限额行 = 无限制（存量行为不变，不调判定核心）。

    判定唯一权威 = TS 核心 ``sidecar/src/key-limit.ts``（双引擎第三十八批
    A，IPC ``key.limit``）：吊销 / 模型超范围 / 周期花费达上限的规则已
    全删 Python 旧公式，本函数只做适配——读限额行、按核心 need_spend
    两段式读账本花费、渲染 detail 文案、达上限时落 ``limit_exceeded``
    状态 + 审计（停用是持久状态，不是每次现算）。进 IPC 的只有状态枚举、
    允许模型 id、请求模型 id、cap/cost 数字与周期天数，config_id 与
    Key 材料不进。核心不可用且有限额行时 fail-closed 返回
    ``KEY_LIMIT_EVALUATION_UNAVAILABLE`` 拦截（两调用方异常即放行，
    抛错会被吞成放行，故必须返回拦截 dict）。
    """
    from src.common.spend_value import spend_id_or_none

    raw_cid = spend_id_or_none(config_id)
    raw_model = spend_id_or_none(model_name)
    # cap-check-c: shadow id/model spellings are the canonical
    # identity, never a lookup miss reading unrestricted.
    cid = judged_config_id(raw_cid) if raw_cid else raw_cid
    cleaned_model = judged_allowed_models([raw_model]) \
        if raw_model else None
    model = cleaned_model[0] if cleaned_model else None
    if cid is None or model is None:
        # spend-check-b: a garbage id/model stringified into a
        # lookup miss and read unrestricted; fail closed.
        return {
            "code": CODE_EVALUATION_UNAVAILABLE,
            "detail": (
                "这把 Key 的标识已损坏，已按安全口径暂时"
                "停用该 Key；请重新设置可用模型范围与花费上限。"
            ),
        }
    if not cid:
        return None
    limit_store = store or get_key_limit_store()
    limits = limit_store.get(cid)
    if limits is None:
        return None
    if limits.get("invalid"):
        # Corrupt stored row: block, never crash into the
        # callers' allow-on-exception path, never unrestricted.
        return {
            "code": CODE_EVALUATION_UNAVAILABLE,
            "detail": (
                "这把 Key 的限额记录已损坏，已按安全口径暂时"
                "停用该 Key；请重新设置可用模型范围与花费上限。"
            ),
        }
    facts: dict[str, Any] = {
        "status": limits["status"],
        "allowed_models": limits["allowed_models"],
        "model": model,
        "spend_cap": limits["spend_cap"],
        "period_days": limits["period_days"],
    }
    from src.dual_engine import key_limit as contract

    from src.common.spend_value import (
        key_limit_verdict_or_none,
        spend_cost_fact,
    )

    try:
        verdict = key_limit_verdict_or_none(
            contract.default_client().call(
                "evaluate", contract.GLOBAL_SPACE, facts),
            facts, phase=1)
        if verdict is not None and verdict["status"] == "need_spend":
            # 两段式保旧顺序：吊销/超范围已在核心先判，账本只在此读；
            # 未定价 cost=None 如实进 IPC，核心不拦截、不按 0 读。
            spend = key_spend(cid, days=limits["period_days"])
            if type(spend) is not dict:
                raise ValueError("ledger spend shape invalid")
            ok, cost = spend_cost_fact(spend.get("cost"))
            if not ok:
                raise ValueError("ledger cost fact invalid")
            facts["cost"] = cost
            verdict = key_limit_verdict_or_none(
                contract.default_client().call(
                    "evaluate", contract.GLOBAL_SPACE, facts),
                facts, phase=2, cost=cost)
    except Exception:  # noqa: BLE001 - 核心不可用 fail-closed 拦截
        logger.warning(
            "key limit core unavailable for config %s; blocking",
            cid,
            exc_info=True,
        )
        return {
            "code": CODE_EVALUATION_UNAVAILABLE,
            "detail": (
                "这把 Key 设有限额，但限额判定核心此刻不可用，已按"
                "安全口径暂时停用该 Key；核心恢复后自动恢复判定，"
                "无需改限额。"
            ),
        }
    status = verdict.get("status") if verdict else None
    if status == "allow":
        return None
    code = verdict.get("code") if verdict else ""
    if status == "block" and code == CODE_REVOKED:
        return {
            "code": CODE_REVOKED,
            "detail": "这把 Key 已被吊销，不能再用于任何调用。",
        }
    if status == "block" and code == CODE_OUT_OF_SCOPE:
        return {
            "code": CODE_OUT_OF_SCOPE,
            "detail": f"这把 Key 的可用模型范围不包含「{model}」，已跳过该 Key。",
        }
    if status == "block" and code == CODE_LIMIT_EXCEEDED:
        cost = verdict["cost"]
        cap = verdict["spend_cap"]
        period_days = verdict["period_days"]
        if verdict["transition"] is True:
            limit_store.set_status(
                cid,
                STATUS_LIMIT_EXCEEDED,
                reason=(
                    f"近 {period_days} 天花费 {cost:.4f}"
                    f" 已达到上限 {cap:.4f}"
                ),
                actor="key-limit-guard",
            )
        return {
            "code": CODE_LIMIT_EXCEEDED,
            "detail": (
                f"这把 Key 近 {period_days} 天的花费已达到"
                f"上限 {cap:.4f}，已停用；提高上限或等待周期滚动后"
                "由管理者恢复，不会自动充值。"
            ),
        }
    # 核心返回了无法识别的裁定：fail-closed，不编造放行。
    logger.warning(
        "key limit core returned unrecognised verdict for config %s",
        cid,
    )
    return {
        "code": CODE_EVALUATION_UNAVAILABLE,
        "detail": (
            "这把 Key 设有限额，但限额判定核心返回了无法识别的结果，"
            "已按安全口径暂时停用该 Key。"
        ),
    }


# --------------------------------------------------------------------------- #
# 状态数据面（只显状态，永不显 Key 本身——连脱敏串都不给）
# --------------------------------------------------------------------------- #


def key_status_payload(
    config: Dict[str, Any], *, store: Optional[KeyLimitStore] = None
) -> Dict[str, Any]:
    """把一条模型配置的公开行 + 限额 + 账本聚合成 Key 状态面。

    ``config`` 是 ``ModelConfigStore`` 的公开行（本身不含 Key 明文/密文）。
    本函数**刻意不输出** ``api_key_masked``：状态面的契约是只有状态，
    没有任何 Key 片段。
    """
    # spend-check-b: config/spend shapes judged -- container
    # fields never ride raw (secret included), "false" flags
    # never read present/valid, garbage spend reads unknown.
    from src.common.spend_value import (
        spend_id_or_none,
        spend_text_or_none,
        spend_view_or_empty,
    )

    if type(config) is not dict:
        config = {}
    cid = spend_id_or_none(config.get("id")) or ""
    limits = (store or get_key_limit_store()).get(cid) if cid else None
    if type(limits) is not dict:
        limits = None
    spend30 = key_spend(cid, days=30)
    period_days = limits["period_days"] if limits else DEFAULT_PERIOD_DAYS
    if type(period_days) is not int or not 1 <= period_days <= 366:
        period_days = DEFAULT_PERIOD_DAYS
    spend_period = spend30 if period_days == 30 else key_spend(
        cid, days=period_days)

    present = config.get("api_key_set") is True
    raw_status = spend_text_or_none(config.get("api_key_status")) or ""
    if not present:
        validity = "missing"
    elif raw_status == "needs_reentry":
        validity = "invalid"
    elif config.get("verified") is True:
        validity = "valid"
    else:
        validity = "unknown"

    limit_status = "none" if limits is None else limits.get("status")
    if limit_status not in _KEY_STATUSES and limits is not None:
        limit_status = STATUS_ACTIVE
    allowed = limits.get("allowed_models") if limits else None
    if allowed is not None:
        allowed = _allowed_or_none(allowed)
    cap = limits.get("spend_cap") if limits else None
    if cap is not None:
        cap = _cap_or_none(cap)
    return {
        "id": cid,
        "name": spend_text_or_none(config.get("name")),
        "provider": spend_text_or_none(config.get("provider")),
        "vendor": spend_text_or_none(config.get("vendor")),
        "model": spend_text_or_none(config.get("model")),
        "enabled": parse_bool(config.get("enabled")),
        "key_present": present,
        "validity": validity,
        "last_verified_at": spend_text_or_none(
            config.get("last_verified_at"), 64),
        "limit_status": limit_status,
        "limits_invalid": bool(
            limits and limits.get("invalid") is True),
        "allowed_models": allowed,
        "period_days": period_days,
        "spend_cap": cap,
        "spend_period": {
            "days": period_days,
            **spend_view_or_empty(spend_period),
        },
        "spend_30d": spend_view_or_empty(spend30),
        "last_used_at": spend_text_or_none(
            spend30.get("last_used_at"), 64)
        if type(spend30) is dict else None,
    }


__all__ = [
    "CODE_EVALUATION_UNAVAILABLE",
    "CODE_LIMIT_EXCEEDED",
    "CODE_OUT_OF_SCOPE",
    "CODE_REVOKED",
    "DEFAULT_PERIOD_DAYS",
    "ENV_DB",
    "KeyLimitStore",
    "STATUS_ACTIVE",
    "STATUS_LIMIT_EXCEEDED",
    "STATUS_REVOKED",
    "evaluate_key",
    "get_key_limit_store",
    "key_spend",
    "key_status_payload",
    "reset_key_limit_store",
]
