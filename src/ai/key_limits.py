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

存储：独立 SQLite 文件 ``key_limits.sqlite3``（数据根下），
可用 ``JARVIS_KEY_LIMITS_DB`` 覆盖。只存 config_id 与限额数字，
没有任何凭据材料，因此可以随普通数据备份走。
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from typing import Any, Dict, List, Optional

from src.common.data_paths import resolve_store_path
from src.common.sqlite_no_mmap import apply_no_mmap

logger = logging.getLogger(__name__)

ENV_DB = "JARVIS_KEY_LIMITS_DB"

STATUS_ACTIVE = "active"
STATUS_LIMIT_EXCEEDED = "limit_exceeded"
STATUS_REVOKED = "revoked"
_KEY_STATUSES = {STATUS_ACTIVE, STATUS_LIMIT_EXCEEDED, STATUS_REVOKED}

CODE_REVOKED = "KEY_REVOKED"
CODE_OUT_OF_SCOPE = "KEY_MODEL_OUT_OF_SCOPE"
CODE_LIMIT_EXCEEDED = "KEY_SPEND_LIMIT_EXCEEDED"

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


def _now_iso() -> str:
    from src._time import utc_now

    return utc_now().isoformat()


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
            actor=str(actor or ""),
            model_config_id=str(config_id or ""),
            **fields,
        )
    except Exception as exc:  # noqa: BLE001 - 审计失败要留痕，但不能阻断主链路
        logger.error(
            "key-limit audit emit failed action=%s config=%s: %s",
            action,
            config_id,
            exc,
            exc_info=True,
        )


class KeyLimitStore:
    """限额表读写（线程安全、单文件 SQLite）。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(
            db_path
            or resolve_store_path(
                "key_limits.sqlite3",
                os.path.join("data", "key_limits.sqlite3"),
                env_var=ENV_DB,
            )
        )
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

    def _connect(self) -> sqlite3.Connection:
        with self._lock:
            if self._conn is None:
                parent = os.path.dirname(os.path.abspath(self._db_path))
                os.makedirs(parent, exist_ok=True)
                conn = sqlite3.connect(self._db_path, check_same_thread=False)
                conn.row_factory = sqlite3.Row
                apply_no_mmap(conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
                conn.execute("PRAGMA secure_delete=ON")
                conn.executescript(_SCHEMA)
                conn.commit()
                self._conn = conn
            return self._conn

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        allowed: Optional[List[str]] = None
        raw = row["allowed_models"]
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    allowed = [str(item) for item in parsed if str(item).strip()]
            except (TypeError, ValueError):
                allowed = None
        return {
            "config_id": row["config_id"],
            "allowed_models": allowed,
            "period_days": int(row["period_days"] or DEFAULT_PERIOD_DAYS),
            "spend_cap": (
                float(row["spend_cap"]) if row["spend_cap"] is not None else None
            ),
            "status": str(row["status"] or STATUS_ACTIVE),
            "status_reason": str(row["status_reason"] or ""),
            "updated_at": str(row["updated_at"] or ""),
            "updated_by": str(row["updated_by"] or ""),
        }

    def get(self, config_id: str) -> Optional[Dict[str, Any]]:
        cid = str(config_id or "").strip()
        if not cid:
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
        cid = str(config_id or "").strip()
        if not cid:
            raise ValueError("config_id 不能为空")
        current = self.get(cid) or {
            "allowed_models": None,
            "period_days": DEFAULT_PERIOD_DAYS,
            "spend_cap": None,
            "status": STATUS_ACTIVE,
            "status_reason": "",
        }
        new_allowed = current["allowed_models"]
        if allowed_models is not None:
            cleaned = [str(m).strip() for m in allowed_models if str(m).strip()]
            new_allowed = cleaned or None
        new_period = current["period_days"]
        if period_days is not None:
            new_period = int(period_days)
            if not 1 <= new_period <= 366:
                raise ValueError("统计周期必须在 1-366 天之间")
        new_cap = current["spend_cap"]
        if spend_cap is not None:
            new_cap = float(spend_cap)
            if new_cap < 0:
                raise ValueError("花费上限不能为负数")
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
                        str(actor or ""),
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
        cid = str(config_id or "").strip()
        if not cid:
            raise ValueError("config_id 不能为空")
        if status not in _KEY_STATUSES:
            raise ValueError(f"未知 Key 状态：{status}")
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
                            str(reason or ""),
                            _now_iso(),
                            str(actor or ""),
                        ),
                    )
                else:
                    conn.execute(
                        "UPDATE key_limits SET status = ?, status_reason = ?,"
                        " updated_at = ?, updated_by = ? WHERE config_id = ?",
                        (
                            status,
                            str(reason or ""),
                            _now_iso(),
                            str(actor or ""),
                            cid,
                        ),
                    )
        _audit(
            "ai.key_limit.status",
            actor,
            cid,
            "success" if status == STATUS_ACTIVE else "failure",
            status=status,
            reason=str(reason or ""),
        )
        return self.get(cid) or {}


_store: Optional[KeyLimitStore] = None
_store_lock = threading.Lock()


def get_key_limit_store() -> KeyLimitStore:
    global _store
    with _store_lock:
        if _store is None:
            _store = KeyLimitStore()
        return _store


def reset_key_limit_store() -> None:
    global _store
    with _store_lock:
        _store = None


# --------------------------------------------------------------------------- #
# 按 Key 归集的花费（账本维度）
# --------------------------------------------------------------------------- #


def key_spend(config_id: str, *, days: Optional[int] = None) -> Dict[str, Any]:
    """某把 Key 在窗口内的花费汇总（账本 ``key_id`` 维度）。

    成本口径与账本一致：未定价模型 ``cost=None`` 且
    ``pricing_status="unknown"``，绝不按 0 元汇报。
    """
    from src.gateway.account_usage import key_usage_summary

    return key_usage_summary(str(config_id or ""), days=days)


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
    中文 ``detail``。没有限额行 = 无限制（存量行为不变）。

    达上限的副作用：状态落 ``limit_exceeded`` + 审计（停用是持久状态，
    不是每次现算——管理者在状态面能看到"为什么停了"）。
    """
    cid = str(config_id or "").strip()
    if not cid:
        return None
    limit_store = store or get_key_limit_store()
    limits = limit_store.get(cid)
    if limits is None:
        return None
    status = limits["status"]
    if status == STATUS_REVOKED:
        return {
            "code": CODE_REVOKED,
            "detail": "这把 Key 已被吊销，不能再用于任何调用。",
        }
    allowed = limits["allowed_models"]
    model = str(model_name or "").strip()
    if allowed and model and model not in allowed:
        return {
            "code": CODE_OUT_OF_SCOPE,
            "detail": f"这把 Key 的可用模型范围不包含「{model}」，已跳过该 Key。",
        }
    cap = limits["spend_cap"]
    if cap is not None:
        spend = key_spend(cid, days=limits["period_days"])
        cost = spend.get("cost")
        if cost is not None and float(cost) >= float(cap):
            if status != STATUS_LIMIT_EXCEEDED:
                limit_store.set_status(
                    cid,
                    STATUS_LIMIT_EXCEEDED,
                    reason=(
                        f"近 {limits['period_days']} 天花费 {float(cost):.4f}"
                        f" 已达到上限 {float(cap):.4f}"
                    ),
                    actor="key-limit-guard",
                )
            return {
                "code": CODE_LIMIT_EXCEEDED,
                "detail": (
                    f"这把 Key 近 {limits['period_days']} 天的花费已达到"
                    f"上限 {float(cap):.4f}，已停用；提高上限或等待周期滚动后"
                    "由管理者恢复，不会自动充值。"
                ),
            }
    return None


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
    cid = str(config.get("id") or "")
    limits = (store or get_key_limit_store()).get(cid)
    spend30 = key_spend(cid, days=30)
    period_days = limits["period_days"] if limits else DEFAULT_PERIOD_DAYS
    spend_period = spend30 if period_days == 30 else key_spend(cid, days=period_days)

    present = bool(config.get("api_key_set"))
    raw_status = str(config.get("api_key_status") or "")
    if not present:
        validity = "missing"
    elif raw_status == "needs_reentry":
        validity = "invalid"
    elif config.get("verified"):
        validity = "valid"
    else:
        validity = "unknown"

    limit_status = "none" if limits is None else limits["status"]
    return {
        "id": cid,
        "name": config.get("name"),
        "provider": config.get("provider"),
        "vendor": config.get("vendor"),
        "model": config.get("model"),
        "enabled": bool(config.get("enabled")),
        "key_present": present,
        "validity": validity,
        "last_verified_at": config.get("last_verified_at"),
        "limit_status": limit_status,
        "allowed_models": limits["allowed_models"] if limits else None,
        "period_days": period_days,
        "spend_cap": limits["spend_cap"] if limits else None,
        "spend_period": {
            "days": period_days,
            "cost": spend_period.get("cost"),
            "pricing_status": spend_period.get("pricing_status"),
            "calls": spend_period.get("calls"),
            "total_tokens": spend_period.get("total_tokens"),
        },
        "spend_30d": {
            "cost": spend30.get("cost"),
            "pricing_status": spend30.get("pricing_status"),
            "calls": spend30.get("calls"),
            "total_tokens": spend30.get("total_tokens"),
        },
        "last_used_at": spend30.get("last_used_at"),
    }


__all__ = [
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
