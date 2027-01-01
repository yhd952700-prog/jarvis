"""员工级预算：调用次数 / token / 费用上限，按天、周、月结算。

设计约束（为什么这样做）
------------------------
* **上限必须真的拦住**：派活前在这里做判定，超限由调用方转成 402，
  流程在第一个模型调用之前就停下；只在界面上"提示"不算实现。
* **费用只算算得出来的**：单价沿用 ``ModelRegistry.estimated_cost_per_1k``，
  经 ``BillingEngine`` 计算；没有价格的模型**不按 0 元入账**，而是标记
  ``cost_complete=False``——费用上限因此在存在未定价模型时"无法完全核算"，
  接口必须如实说出来，不能假装拦住了。
* **用量以真实快照为准**：优先用 provider 上报的 calls/tokens；若 provider
  没上报（例如 Mock），完成一次目标仍按 1 次调用计（派发本身），否则上限
  会永远不触发。快照里 ``last_source`` 记录这次用的是哪种口径。
* 存储沿用 ndjson/json + 原子写 + 进程内写锁的既有约定。
* **判定唯一引擎**：阈值判定全部委托 Paperclip ``budget_policy``
  （core-fusion batch2 B，旧自研比较已删）；本模块只做存储、周期
  重置与调用方硬执行（用户自设限额）。软预算面 blocks_work 恒
  False 不受影响。
"""

from __future__ import annotations
import math

import json
import logging
import os
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.common.atomic_write import atomic_write_text
from src.common.name_clean import clean_required_name
from src.common.data_paths import (
    effective_store_read_path,
    legacy_store_filename,
    workspace_store_path,
)
from src.common.bool_value import parse_bool, parse_bool_or_none
from src.common.budget_value import (
    MAX_BUDGET_STORE_BYTES,
    MAX_RELEASE_HOURS,
    MAX_RELEASE_ROWS,
    MAX_SUMMARY_ROWS,
    MAX_USAGE_BUCKETS,
    backup_path_or_none,
    cost_limit_or_none,
    id_or_none,
    judged_release_row,
    snapshot_count,
    stored_count_or_none,
    text_or_empty,
    limit_int_or_none,
    period_or_none,
    release_grant,
    shadow_fields_or_none,
    stored_release_extra,
    task_id_or_none,
    warn_ratio_or_none,
)

logger = logging.getLogger(__name__)

_FILENAME = "jarvis_employee_budgets.json"
_VERSION = 1
_PROCESS_WRITE_LOCK = threading.RLock()

PERIODS = ("day", "week", "month")

#: 默认上限（Hughes 2026-12-21 批准落地）：单员工每天费用
#: 5 美元、单任务费用 1 美元，80% 接近提醒，未配置即自动套用。
#: 显式配置（含显式 null 不限、enabled=False 停用）照旧尊重，
#: 默认只补未配置/缺项，不覆盖用户已定值。
DEFAULT_LIMITS = {
    "employee_cost_limit_per_day": 5.0,
    "task_cost_limit": 1.0,
    "warn_ratio": 0.8,
    "applied_automatically": True,
}
#: 兼容旧字段名（视图 suggested_limits 键保留，值即默认上限）。
SUGGESTED_LIMITS = DEFAULT_LIMITS
PERIOD_LABELS = {"day": "每天", "week": "每周", "month": "每月"}

#: 单个员工名字的合理长度上限（与员工名一致）。
_NAME_LIMIT = 128

# Shadow-spelled fields are the same fields (budget-check-k):
# exact-key reads erased shadow usage to zero, reset shadow
# policies to defaults and read a shadow top level as empty.
_POLICY_FIELDS = ("enabled", "calls_limit", "tokens_limit",
                  "cost_limit", "period", "warn_ratio",
                  "task_calls_limit", "task_tokens_limit",
                  "task_cost_limit")
_USAGE_FIELDS = ("calls", "tokens", "cost", "cost_complete",
                 "cost_unknown_calls", "last_source", "updated_at")
_ENTRY_FIELDS = ("policy", "window", "usage", "releases",
                 "space_id", "updated_at", "agent_id",
                 "employee_name")
_TASK_ENTRY_FIELDS = ("task_id", "employee", "agent_id",
                      "space_id", "policy", "usage", "releases",
                      "updated_at")
_SNAPSHOT_FIELDS = ("calls", "total_tokens", "by_label", "model",
                    "tokens_in", "tokens_out")


def _fields(record: Any, known) -> Optional[Dict[str, Any]]:
    """Shadow-judged known fields; {} non-dict, None conflict."""
    if type(record) is not dict:
        return {}
    return shadow_fields_or_none(record, known)


class BudgetError(ValueError):
    """预算参数本身不合法：调用方应按 400 处理。"""


class BudgetStoreError(RuntimeError):
    """预算表读写失败：调用方必须当成"本次操作没有完成"。"""


class BudgetExceeded(RuntimeError):
    """本期额度已用完：派活必须在这一步被拦下，而不是先跑再记账。"""

    def __init__(self, employee: str, violations: List[Dict[str, Any]], view: Dict[str, Any]):
        self.employee = employee
        self.violations = violations
        self.view = view
        message = "；".join(str(item.get("message") or "") for item in violations)
        super().__init__(message or f"员工「{employee}」本期额度已用完，已拦下本次派活。")


def default_path() -> str:
    return workspace_store_path(_FILENAME)


def legacy_default_path() -> str:
    """改名前旧名路径（与 default_path 同一解析口径，只换文件名）。"""
    return workspace_store_path(legacy_store_filename(_FILENAME))


# ─── 周期 ──────────────────────────────────────────────────────


def _window_key(period: str, now: Optional[datetime] = None) -> str:
    """当前周期的稳定键：天=YYYY-MM-DD，周=YYYY-Www，月=YYYY-MM。"""
    moment = now or datetime.now()
    if period == "week":
        year, week, _ = moment.isocalendar()
        return f"{year}-W{week:02d}"
    if period == "month":
        return moment.strftime("%Y-%m")
    return moment.strftime("%Y-%m-%d")


def _period_bounds(
    period: str, now: Optional[datetime] = None
) -> Tuple[datetime, datetime]:
    """返回当前周期的 [起点, 下次重置) 两个本地时间点。"""
    moment = now or datetime.now()
    if period == "week":
        start = (moment - timedelta(days=moment.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return start, start + timedelta(days=7)
    if period == "month":
        start = moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
        return start, end
    start = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


# ─── 参数归一化 ────────────────────────────────────────────────


#: Reserved placeholder spellings never name a budget bucket
#: (redteam-check-b; role:/global_legacy already refused by
#: principal judgement).
_RESERVED_EMPLOYEE_NAMES = frozenset(
    {"null", "none", "undefined", "n/a"})


def _clean_name(name: str) -> str:
    if type(name) is not str:
        raise BudgetError("员工名必须是文本。")
    cleaned = clean_required_name(name, label="员工名", limit=_NAME_LIMIT,
                                  error=BudgetError)
    # Redteam-check-b: the budget bucket key is the canonical
    # principal identity.  A homoglyph name (аlice) used to pass
    # require forever while record dropped its usage -- unlimited
    # spend; human:alice / fullwidth alice were second buckets
    # beside alice; role:admin / null got buckets of their own.
    from src.common.principal_names import principal_or_none

    canonical = principal_or_none(cleaned)
    if canonical is None or \
            canonical.casefold() in _RESERVED_EMPLOYEE_NAMES:
        raise BudgetError("员工名不是可识别的员工身份。")
    return canonical


def _clean_id(value: Any, label: str) -> str:
    """Agent/space identity: empty is unbound, garbage
    is a BudgetError -- never a str() repr key."""
    judged = id_or_none(value)
    if judged is None:
        raise BudgetError(f"{label} 必须是单行文本。")
    return judged


def _optional_int(value: Any, label: str, *, maximum: int) -> Optional[int]:
    try:
        return limit_int_or_none(value, maximum)
    except ValueError as exc:
        raise BudgetError(f"{label}必须是 0 到 {maximum} 的整数。") from exc


def _optional_cost(value: Any) -> Optional[float]:
    try:
        return cost_limit_or_none(value)
    except ValueError as exc:
        raise BudgetError(
            "费用上限必须是 0 到 1e9 的有限数字，不限请传 null。"
        ) from exc


def _clean_period(value: Any) -> str:
    period = period_or_none(value)
    if period is None:
        raise BudgetError("重置周期只能是 day / week / month。")
    return period


def _empty_policy(task: bool = False) -> Dict[str, Any]:
    """默认策略：员工每天 5 美元、单任务 1 美元（Hughes 批准）。

    ``task=True`` 是单任务记录的策略形状：cost_limit 即单任务
    封顶 1 美元，不再带 task_* 二级字段语义。
    """
    return {
        "enabled": True,
        "calls_limit": None,
        "tokens_limit": None,
        "cost_limit": DEFAULT_LIMITS["task_cost_limit"] if task
        else DEFAULT_LIMITS["employee_cost_limit_per_day"],
        "period": "day",
        "warn_ratio": DEFAULT_LIMITS["warn_ratio"],
        "task_calls_limit": None,
        "task_tokens_limit": None,
        "task_cost_limit": None if task
        else DEFAULT_LIMITS["task_cost_limit"],
    }


def _safe_policy(raw: Any, *, task: bool = False) -> Optional[Dict[str, Any]]:
    """磁盘上的策略可能被手改坏：坏值退回默认，不因此整表不可用。

    存量值必须逐字段过同一套归一校验：旧实现把 base 原样展开，
    cost_limit=NaN/负数/字符串等坏值不被发现，判定面拿到坏
    上限永不超限（fail-open，ratelimit-sweep 2026-12-26）。
    显式 null 是用户已定的不限，归一后仍为 null，不被默认覆盖。
    """
    if type(raw) is not dict:
        return None
    fields = shadow_fields_or_none(raw, _POLICY_FIELDS)
    if fields is None:
        logger.warning("employee budget: conflicting stored policy ignored")
        return _empty_policy(task=task)
    try:
        return _normalise_policy(fields, task=task)
    except (BudgetError, TypeError, ValueError, OverflowError):
        logger.warning("employee budget: invalid stored policy ignored")
        return _empty_policy(task=task)


def _normalise_policy(raw: Dict[str, Any], base: Optional[Dict[str, Any]] = None,
                      *, task: bool = False) -> Dict[str, Any]:
    # 缺项补默认（Hughes 批准的 5/1 美元）；base 里显式 null 是
    # 用户已定的不限，dict 展开后仍为 null，不被默认覆盖。
    judged_raw = shadow_fields_or_none(raw, _POLICY_FIELDS) \
        if type(raw) is dict else None
    if judged_raw is None:
        raise BudgetError("预算参数字段冲突。")
    raw = judged_raw
    judged_base = shadow_fields_or_none(base, _POLICY_FIELDS) \
        if type(base) is dict else {}
    policy = {**_empty_policy(task=task), **(judged_base or {})}
    if "enabled" in raw and raw["enabled"] is not None:
        enabled = raw["enabled"] if isinstance(raw["enabled"], bool) \
            else parse_bool_or_none(raw["enabled"])
        if enabled is None:
            raise BudgetError("enabled 必须是布尔值。")
        policy["enabled"] = enabled
    if "calls_limit" in raw:
        policy["calls_limit"] = _optional_int(
            raw["calls_limit"], "调用次数上限", maximum=1_000_000_000
        )
    if "tokens_limit" in raw:
        policy["tokens_limit"] = _optional_int(
            raw["tokens_limit"], "token 上限", maximum=1_000_000_000_000
        )
    if "cost_limit" in raw:
        policy["cost_limit"] = _optional_cost(raw["cost_limit"])
    if "period" in raw and raw["period"] is not None and \
            not (type(raw["period"]) is str and raw["period"] == ""):
        policy["period"] = _clean_period(raw["period"])
    if "warn_ratio" in raw and raw["warn_ratio"] is not None and \
            not (type(raw["warn_ratio"]) is str
                 and raw["warn_ratio"] == ""):
        try:
            policy["warn_ratio"] = warn_ratio_or_none(raw["warn_ratio"])
        except ValueError as exc:
            raise BudgetError("接近提醒比例必须在 0 和 1 之间。") from exc
    for key, label, maximum in (
        ("task_calls_limit", "单任务调用次数上限", 1_000_000_000),
        ("task_tokens_limit", "单任务 token 上限", 1_000_000_000_000),
    ):
        if key in raw:
            policy[key] = _optional_int(raw[key], label, maximum=maximum)
    if "task_cost_limit" in raw:
        policy["task_cost_limit"] = _optional_cost(raw["task_cost_limit"])
    return policy


def _empty_usage() -> Dict[str, Any]:
    return {
        "calls": 0,
        "tokens": 0,
        "cost": 0.0,
        "cost_complete": True,
        "cost_unknown_calls": 0,
        "last_source": "",
        "updated_at": "",
    }


# Stored usage that is non-finite/malformed is poisoned
# evidence, not zero spend: NaN cost used to normalise to
# 0.0 (max(0.0, nan)) and Inf calls crashed int(). Fail
# closed with a sentinel above every legal limit (cost
# limit max 1e9) and cost_complete=False until the window
# resets or the record is repaired.
_POISONED_COUNT = 10 ** 15
_POISONED_COST = 1e12


def _stored_count(value: Any) -> int:
    judged = stored_count_or_none(value)
    return _POISONED_COUNT if judged is None else judged


def _poisoned_usage() -> Dict[str, Any]:
    usage = _empty_usage()
    usage.update({"calls": _POISONED_COUNT,
                  "tokens": _POISONED_COUNT,
                  "cost": _POISONED_COST,
                  "cost_complete": False,
                  "cost_unknown_calls": _POISONED_COUNT})
    return usage


def _normalise_usage(raw: Any) -> Dict[str, Any]:
    usage = _empty_usage()
    if type(raw) is not dict:
        return usage
    fields = shadow_fields_or_none(raw, _USAGE_FIELDS)
    if fields is None:
        # Exact+shadow conflict is ambiguous spend evidence:
        # poisoned, never the smaller reading (budget-check-k).
        return _poisoned_usage()
    usage["calls"] = _stored_count(fields.get("calls"))
    usage["tokens"] = _stored_count(fields.get("tokens"))
    from src.common.money_amount import finite_nonnegative
    raw_cost = fields.get("cost")
    if raw_cost is None or (type(raw_cost) is str and raw_cost == ""):
        usage["cost"] = 0.0
        poisoned = False
    else:
        cost = finite_nonnegative(raw_cost)
        poisoned = cost is None
        usage["cost"] = _POISONED_COST if poisoned else round(cost, 6)
    # Absent reads complete; a present garbage flag is not
    # evidence of completeness (budget-check-k).
    complete = parse_bool_or_none(fields.get("cost_complete")) \
        if "cost_complete" in fields else True
    usage["cost_complete"] = complete is True and not poisoned
    usage["cost_unknown_calls"] = _stored_count(
        fields.get("cost_unknown_calls"))
    usage["last_source"] = text_or_empty(fields.get("last_source"), 64)
    usage["updated_at"] = text_or_empty(fields.get("updated_at"), 64)
    return usage


def _clean_entry(record: Dict[str, Any]) -> Dict[str, Any]:
    """Known employee-row fields only before persisting.

    Stored extra keys (api_key included) used to ride
    through grant/record writes verbatim (budget-check-f);
    policy/usage/releases are re-judged, never raw."""
    fields = _fields(record, _ENTRY_FIELDS)
    if fields is None:
        return {"policy": _empty_policy(), "window": "",
                "usage": _poisoned_usage(), "releases": [],
                "space_id": "", "updated_at": ""}
    entry: Dict[str, Any] = {}
    if type(fields.get("policy")) is dict:
        entry["policy"] = _safe_policy(fields.get("policy"))
    entry["window"] = text_or_empty(fields.get("window"), 32)
    if "usage" in fields:
        entry["usage"] = _normalise_usage(fields.get("usage"))
    entry["releases"] = _clean_releases(fields.get("releases"))
    entry["space_id"] = id_or_none(fields.get("space_id")) or ""
    entry["updated_at"] = text_or_empty(fields.get("updated_at"), 64)
    agent_id = id_or_none(fields.get("agent_id"))
    if agent_id:
        entry["agent_id"] = agent_id
    name = text_or_empty(fields.get("employee_name"), _NAME_LIMIT)
    if name:
        entry["employee_name"] = name
    return entry


def _clean_task_entry(record: Dict[str, Any]) -> Dict[str, Any]:
    fields = _fields(record, _TASK_ENTRY_FIELDS)
    if fields is None:
        return {"task_id": "", "employee": "", "agent_id": "",
                "space_id": "", "policy": _empty_policy(task=True),
                "usage": _poisoned_usage(), "releases": [],
                "updated_at": ""}
    entry: Dict[str, Any] = {
        "task_id": task_id_or_none(fields.get("task_id")) or "",
        "employee": text_or_empty(fields.get("employee"), _NAME_LIMIT),
        "agent_id": id_or_none(fields.get("agent_id")) or "",
        "space_id": id_or_none(fields.get("space_id")) or "",
        "usage": _normalise_usage(fields.get("usage")),
        "releases": _clean_releases(fields.get("releases")),
        "updated_at": text_or_empty(fields.get("updated_at"), 64),
    }
    if type(fields.get("policy")) is dict:
        entry["policy"] = _safe_policy(fields.get("policy"), task=True)
    return entry


#: ci732626: _Store._write re-cleans EVERY row on every
#: write, and cleaning one row runs ~8 TS judgement calls
#: (policy limits/period/warn ratio). Settlement is
#: read-modify-write of the whole document, so N settlements
#: over an N-row table cost O(N^2) judgement IPC calls
#: serialised behind the process write lock -- the
#: 20-concurrent x 10-round closure test timed out at 300s
#: with every worker queued on that lock. Cleaning is a
#: pure function of the row, so memoise it by canonical row
#: JSON (bounded; a changed row is a different key and is
#: re-judged in full, stored garbage still never rides).
_CLEAN_ROW_CACHE: Dict[str, Dict[str, Any]] = {}
_CLEAN_ROW_CACHE_LOCK = threading.Lock()


def _clean_row_cached(kind: str, row: Dict[str, Any]) -> Dict[str, Any]:
    import copy
    import hashlib

    try:
        canonical = json.dumps(
            row, ensure_ascii=False, sort_keys=True,
            allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError):
        canonical = None
    if canonical is None or len(canonical) > 65536:
        return _clean_entry(row) if kind == "employee" \
            else _clean_task_entry(row)
    key = kind + ":" + hashlib.sha256(
        canonical.encode("utf-8")).hexdigest()
    with _CLEAN_ROW_CACHE_LOCK:
        hit = _CLEAN_ROW_CACHE.get(key)
    if hit is not None:
        return copy.deepcopy(hit)
    cleaned = _clean_entry(row) if kind == "employee" \
        else _clean_task_entry(row)
    with _CLEAN_ROW_CACHE_LOCK:
        if len(_CLEAN_ROW_CACHE) >= 4096:
            _CLEAN_ROW_CACHE.clear()
        _CLEAN_ROW_CACHE[key] = copy.deepcopy(cleaned)
    return cleaned


def _locked(fn):
    """Whole read-modify-write under the process write lock.

    Settlement used to read, merge and only lock the final
    write: 200 parallel settlements recorded 23 calls
    (budget-check-f probe), silently loosening the cap."""
    import functools

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with _PROCESS_WRITE_LOCK:
            return fn(*args, **kwargs)
    return wrapper


# ─── IO ────────────────────────────────────────────────────────


def _empty_document() -> Dict[str, Any]:
    return {"version": _VERSION, "employees": {}}


class _Store:
    """预算表的读写（实例很轻，每次操作 new 一个即可）。"""

    def __init__(self, path: Optional[str] = None) -> None:
        if path is not None and type(path) is not str:
            raise BudgetStoreError("预算表路径不合法。")
        self.path = path or default_path()
        # 改名前旧名回退：自动解析路径时，若新文件不存在、旧文件存在，
        # 读旧文件、写新文件（见 _load）；显式传 path 时不回退。
        self._legacy_path = None if path is not None else legacy_default_path()
        self._lock = threading.RLock()

    def _load(self) -> Dict[str, Any]:
        read_path = effective_store_read_path(self.path, self._legacy_path)
        if not os.path.exists(read_path):
            return _empty_document()

        from src.common.json_codec import strict_object_pairs as _no_duplicates

        def _no_nonfinite(token):
            # Stored NaN/Infinity is poisoned evidence, not
            # a number: judged faces cap/skip the sentinel
            # instead of the whole store crashing the gate.
            return "__nonfinite__"

        try:
            with open(read_path, "rb") as handle:
                payload = handle.read(MAX_BUDGET_STORE_BYTES + 1)
            if len(payload) > MAX_BUDGET_STORE_BYTES:
                raise ValueError("store too large")
            raw = json.loads(
                payload.decode("utf-8"),
                object_pairs_hook=_no_duplicates,
                parse_constant=_no_nonfinite)
        except (OSError, ValueError, RecursionError) as exc:
            raise BudgetStoreError(
                "员工预算表读取失败。"
                "为避免在无法确认额度的情况下继续派活，本次派活会被拦下。"
            ) from exc
        if type(raw) is not dict:
            raise BudgetStoreError("员工预算表格式不可识别。")
        top = shadow_fields_or_none(raw, ("employees", "tasks"))
        if top is None:
            raise BudgetStoreError(
                "员工预算表格式不可识别（顶层字段冲突）。")
        employees = top.get("employees")
        if employees is None:
            employees = {}
        elif type(employees) is not dict:
            raise BudgetStoreError(
                "员工预算表格式不可识别（employees 不是对象）。")
        tasks = top.get("tasks")
        if tasks is not None and type(tasks) is not dict:
            raise BudgetStoreError(
                "员工预算表格式不可识别（tasks 不是对象）。")
        # Only known top-level keys survive a load: extra
        # keys (secret-named included) used to ride through
        # every write verbatim (budget-check-e).
        document = {"version": _VERSION, "employees": employees}
        if tasks is not None:
            document["tasks"] = tasks
        return document

    def _write(self, document: Dict[str, Any]) -> None:
        if type(document) is not dict or \
                type(document.get("employees")) is not dict or \
                (document.get("tasks") is not None
                 and type(document.get("tasks")) is not dict):
            raise BudgetStoreError("员工预算表格式不可识别，本次修改没有落盘。")
        try:
            # Raw document must already be strict JSON: a
            # NaN row is rejected, not silently cleaned away
            # (budget-check-e contract).
            json.dumps(document, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError, RecursionError) as exc:
            raise BudgetStoreError(
                "员工预算表写入失败，本次修改没有落盘。") from exc
        # Non-dict rows are not budget evidence: cleaned to an
        # empty entry, never carried verbatim (secret included)
        # through every write (budget-check-k).
        clean = {"version": _VERSION,
                 "employees": {
                     key: _clean_row_cached(
                         "employee",
                         row if type(row) is dict else {})
                     for key, row in document["employees"].items()},
                 "updated_at": _iso(datetime.now())}
        if document.get("tasks") is not None:
            clean["tasks"] = {
                key: _clean_row_cached(
                    "task", row if type(row) is dict else {})
                for key, row in document["tasks"].items()}
        try:
            payload = json.dumps(clean, ensure_ascii=False,
                                 indent=2, allow_nan=False)
        except (TypeError, ValueError, RecursionError) as exc:
            raise BudgetStoreError(
                "员工预算表写入失败，本次修改没有落盘。") from exc
        try:
            atomic_write_text(self.path, payload)
        except OSError as exc:
            raise BudgetStoreError(
                "员工预算表写入失败，本次修改没有落盘。"
            ) from exc

    # -- 公共读写 --------------------------------------------------
    @staticmethod
    def _find_key(employees: Dict[str, Any], name: str = "",
                  agent_id: str = "") -> Optional[str]:
        """定位条目键：不可变 agent_id 优先（键本身或条目内字段），
        其次旧名字键、条目内 employee_name（迁键后旧名仍可读）。
        多条同 id/同名是歧义，抛错 fail-closed，绝不挑一条。"""
        agent_id = id_or_none(agent_id) or ""
        name = text_or_empty(name, _NAME_LIMIT)

        def _record_fields(record: Any) -> Dict[str, Any]:
            fields = _fields(record, _ENTRY_FIELDS)
            if fields is None:
                raise BudgetStoreError(
                    "预算表里有字段冲突的记录，无法确认额度。")
            return fields

        if agent_id:
            matches = [
                key for key, record in employees.items()
                if key == agent_id
                or id_or_none(
                    _record_fields(record).get("agent_id")) == agent_id
            ]
            if len(matches) > 1:
                raise BudgetStoreError(
                    f"预算表里 agent_id「{agent_id}」有多条记录，无法确认额度。"
                )
            if matches:
                return matches[0]
        if name:
            if name in employees:
                return name
            matches = [
                key for key, record in employees.items()
                if text_or_empty(
                    _record_fields(record).get("employee_name"),
                    _NAME_LIMIT) == name
            ]
            if len(matches) > 1:
                raise BudgetStoreError(
                    f"预算表里员工「{name}」有多条记录，无法确认额度。"
                )
            if matches:
                return matches[0]
            # Redteam-check-b: a legacy shadow-spelled row
            # (human:alice / ａｌｉｃｅ / аlice key or name) is
            # this employee's usage, never a fresh bucket beside
            # it; two shadow rows are ambiguity, fail closed.
            from src.common.principal_names import (
                normalize_principal, shadow_fold_text)

            def _shadow(text: Any) -> str:
                if type(text) is not str:
                    return ""
                return shadow_fold_text(
                    normalize_principal(text)).strip()

            wanted = _shadow(name)
            if wanted:
                matches = [
                    key for key, record in employees.items()
                    if _shadow(key) == wanted
                    or _shadow(_record_fields(record).get(
                        "employee_name")) == wanted
                ]
                if len(matches) > 1:
                    raise BudgetStoreError(
                        f"预算表里员工「{name}」有多条记录，无法确认额度。"
                    )
                if matches:
                    return matches[0]
        return None

    def read_entry(self, name: str, agent_id: str = "") -> Dict[str, Any]:
        employees = self._load()["employees"]
        key = self._find_key(employees, name, agent_id)
        record = employees.get(key) if key is not None else {}
        if not isinstance(record, dict):
            record = {}
        return record

    def write_entry(self, name: str, record: Dict[str, Any],
                    agent_id: str = "") -> None:
        if type(record) is not dict:
            raise BudgetStoreError("预算条目格式不可识别。")
        record_fields = _fields(record, _ENTRY_FIELDS)
        if record_fields is None:
            raise BudgetStoreError("预算条目字段冲突。")
        agent_id = id_or_none(agent_id) or id_or_none(
            record_fields.get("agent_id")) or ""
        name = text_or_empty(name, _NAME_LIMIT)
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load()
                employees = document["employees"]
                existing = self._find_key(employees, name, agent_id)
                if not agent_id and existing is not None:
                    old_fields = _fields(
                        employees.get(existing), _ENTRY_FIELDS) or {}
                    agent_id = id_or_none(
                        old_fields.get("agent_id")) or ""
                entry = dict(record)
                if agent_id:
                    entry["agent_id"] = agent_id
                if name:
                    entry.setdefault("employee_name", name)
                # 有不可变 id 时键收敛到 agent_id（旧名键条目整条
                # 迁移，数据不删；employee_name 保留旧名可读）。
                key = agent_id or existing or name
                if existing is not None and existing != key:
                    employees.pop(existing, None)
                employees[key] = entry
                self._write(document)

    def delete_entry(self, name: str, agent_id: str = "") -> bool:
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load()
                key = self._find_key(document["employees"], name, agent_id)
                if key is None:
                    return False
                del document["employees"][key]
                self._write(document)
                return True


# ─── 定价 ──────────────────────────────────────────────────────


def _snapshot_count(value: Any) -> int:
    """Provider snapshot count, judged in budget_value.

    Stored usage poisoning is _stored_count's sentinel."""
    return snapshot_count(value)


def _price_table(models: Iterable[str]) -> Dict[str, float]:
    """按模型注册表取每 1K token 价格；没有价格的不进表（→ 成本未知）。"""
    if type(models) is str:
        models = [models]
    if type(models) not in (list, tuple):
        return {}
    wanted = [text_or_empty(model, 256)
              for model in list(models)[:MAX_USAGE_BUCKETS]]
    wanted = [model for model in wanted if model]
    table: Dict[str, float] = {}
    if not wanted:
        return table
    try:
        from src.models.registry import get_model_registry

        registry = get_model_registry()
    except Exception:  # noqa: BLE001 - 注册表不可用 → 全部按未定价处理
        logger.warning("employee budget: model registry unavailable", exc_info=True)
        return table
    for model in dict.fromkeys(wanted):
        try:
            metadata = registry.get_model(model)
            raw_price = metadata.estimated_cost_per_1k \
                if metadata is not None else None
        except Exception:  # noqa: BLE001 - evil registry row: unpriced
            continue
        if metadata is None:
            continue
        from src.common.money_amount import finite_nonnegative
        price = finite_nonnegative(raw_price)
        if price is None:
            continue
        table[model] = price
    return table


def _cost_for_usage(usage: Dict[str, Any]) -> Tuple[float, bool, int]:
    """从真实 usage 快照算费用：返回 (费用, 是否完整, 未定价调用数)。"""
    from .economy import BillingEngine

    if type(usage) is not dict:
        return 0.0, True, 0
    snap = shadow_fields_or_none(usage, _SNAPSHOT_FIELDS)
    if snap is None:
        return 0.0, False, 1
    buckets = snap.get("by_label")
    rows: List[Tuple[str, int, int, int]] = []
    conflict_calls = 0
    if type(buckets) is dict and buckets:
        for bucket in list(buckets.values())[:MAX_USAGE_BUCKETS]:
            if type(bucket) is not dict:
                continue
            fields = shadow_fields_or_none(
                bucket, ("model", "tokens_in", "tokens_out", "calls"))
            if fields is None:
                conflict_calls += 1
                continue
            rows.append(
                (
                    text_or_empty(fields.get("model"), 256)
                    or text_or_empty(snap.get("model"), 256),
                    _snapshot_count(fields.get("tokens_in")),
                    _snapshot_count(fields.get("tokens_out")),
                    max(1, _snapshot_count(fields.get("calls"))),
                )
            )
    elif _snapshot_count(snap.get("calls")) > 0:
        rows.append(
            (
                text_or_empty(snap.get("model"), 256),
                _snapshot_count(snap.get("tokens_in")),
                _snapshot_count(snap.get("tokens_out")),
                _snapshot_count(snap.get("calls")),
            )
        )
    if not rows:
        return (0.0, False, conflict_calls) if conflict_calls \
            else (0.0, True, 0)
    billing = BillingEngine(
        _price_table([model for model, _, _, _ in rows]))
    unknown_calls = conflict_calls
    try:
        for model, tokens_in, tokens_out, calls in rows:
            billing.record_usage(model, tokens_in, tokens_out)
            if not billing.has_price(model):
                unknown_calls += calls
        report = billing.usage_report()
    except Exception:  # noqa: BLE001 - costing must not crash settle
        return 0.0, False, max(1, unknown_calls)
    if type(report) is not dict:
        return 0.0, False, max(1, unknown_calls)
    from src.common.money_amount import finite_nonnegative
    total = finite_nonnegative(report.get("total_cost"))
    if total is None:
        return 0.0, False, max(1, unknown_calls)
    return (total,
            report.get("total_cost_complete") is True
            and not conflict_calls,
            unknown_calls)


# ─── 判定 ──────────────────────────────────────────────────────


def _evaluate(employee: str, policy: Dict[str, Any], usage: Dict[str, Any], agent_id: str = "", space_id: str = "", releases: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """按上限逐项判定，返回可直接上屏的预算视图。

    判定唯一引擎是 Paperclip budget_policy.evaluate_budget
    （core-fusion batch2 B，旧自研阈值比较已删）：calls=
    attempted_runs、tokens=tokens、cost=billed_micro_usd（保
    sub-cent 精度）；scope=agent（不可变 agent_id 优先）带
    space_id，未定价调用以 unpriced_event_count 进引擎产软警告
    （不按 0 判 ok）。周期重置仍由本 store 的 window 键负责
    （引擎 window=lifetime 只判阈值）。员工上限是用户自设限额，
    硬执行由 require_employee_budget 调用方负责，引擎只判不拦。
    """
    from src.integrations.paperclip.budget_policy import (
        BudgetMetric,
        BudgetPolicy,
        BudgetScopeType,
        BudgetWindowKind,
        evaluate_budget,
        evaluate_usd_budget,
        evaluation_view,
    )

    # Direct garbage shapes judge fail-closed, never crash
    # int()/float() raw or read unlimited (budget-check-k).
    policy_fields = _fields(policy, _POLICY_FIELDS)
    policy = _safe_policy(policy_fields) if policy_fields \
        else _empty_policy()
    usage_fields = _fields(usage, _USAGE_FIELDS)
    usage = _normalise_usage(usage_fields) \
        if usage_fields is not None else _poisoned_usage()
    violations: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    active_releases = _active_releases(releases)
    extra = stored_release_extra(active_releases)
    remaining: Dict[str, Optional[float]] = {"calls": None, "tokens": None, "cost": None}
    notes: List[str] = []
    evaluations: List[Dict[str, Any]] = []
    enabled = parse_bool(policy.get("enabled", True), True)
    scope_id = (id_or_none(agent_id) or "") or employee
    space = id_or_none(space_id) or ""
    if space == "global":
        space = ""

    def _over(result: Any) -> bool:
        # Employee legacy semantics: limit 0 blocks immediately
        # (calls_limit=0 first dispatch 402), where upstream
        # zero-amount idle evaluation stays ok. remaining<=0 is
        # the engine verdict equivalent to used>=limit for every
        # limit including 0, without altering upstream semantics.
        return result.remaining_amount <= 0

    calls_limit = policy.get("calls_limit")
    if calls_limit is not None:
        calls_limit = int(calls_limit) + int(extra["extra_calls"])
        used_calls = int(usage.get("calls") or 0)
        result = evaluate_budget(BudgetPolicy(
            scope_type=BudgetScopeType.AGENT, scope_id=scope_id,
            space_id=space, amount=int(calls_limit),
            metric=BudgetMetric.ATTEMPTED_RUNS,
            window_kind=BudgetWindowKind.LIFETIME,
            hard_stop_enabled=True, is_active=enabled), used_calls)
        evaluations.append(evaluation_view(result))
        remaining["calls"] = max(0, result.remaining_amount)
        if _over(result):
            violations.append({
                "kind": "calls", "limit": int(calls_limit), "used": used_calls,
                "message": (f"「{employee}」本期调用次数已用完"
                            f"（{used_calls}/{int(calls_limit)} 次），本次派活已拦下。")})

    tokens_limit = policy.get("tokens_limit")
    if tokens_limit is not None:
        tokens_limit = int(tokens_limit) + int(extra["extra_tokens"])
        used_tokens = int(usage.get("tokens") or 0)
        result = evaluate_budget(BudgetPolicy(
            scope_type=BudgetScopeType.AGENT, scope_id=scope_id,
            space_id=space, amount=int(tokens_limit),
            metric=BudgetMetric.TOKENS,
            window_kind=BudgetWindowKind.LIFETIME,
            hard_stop_enabled=True, is_active=enabled), used_tokens)
        evaluations.append(evaluation_view(result))
        remaining["tokens"] = max(0, result.remaining_amount)
        if _over(result):
            violations.append({
                "kind": "tokens", "limit": int(tokens_limit), "used": used_tokens,
                "message": (f"「{employee}」本期 token 已用完"
                            f"（{used_tokens}/{int(tokens_limit)}），本次派活已拦下。")})

    cost_limit = policy.get("cost_limit")
    if cost_limit is not None:
        cost_limit = round(float(cost_limit) + extra["extra_cost"], 6)
    cost_complete = usage.get("cost_complete") is True
    if cost_limit is not None:
        used_cost = float(usage.get("cost") or 0.0)
        result = evaluate_usd_budget(
            limit_usd=float(cost_limit), observed_usd=used_cost,
            scope_type=BudgetScopeType.AGENT, scope_id=scope_id,
            space_id=space, window_kind=BudgetWindowKind.LIFETIME,
            hard_stop_enabled=True, is_active=enabled,
            unpriced_event_count=int(usage.get("cost_unknown_calls") or 0))
        evaluations.append(evaluation_view(result))
        remaining["cost"] = round(max(0.0, result.remaining_amount / 1_000_000), 6)
        if _over(result):
            violations.append({
                "kind": "cost", "limit": float(cost_limit),
                "used": round(used_cost, 6),
                "message": (f"「{employee}」本期费用已超出上限"
                            f"（{round(used_cost, 6)}/{float(cost_limit)}，按模型登记价格换算），"
                            "本次派活已拦下。")})
        if not cost_complete:
            notes.append(
                "费用上限无法完全核算：本期有用量的模型暂无价格，"
                "这部分没有计入费用（调用次数与 token 上限不受影响）。")

    try:
        warn_ratio = warn_ratio_or_none(policy.get("warn_ratio")) or 0.8
    except ValueError:
        warn_ratio = 0.8
    for kind, used, limit in (
        ("calls", int(usage.get("calls") or 0), calls_limit),
        ("tokens", int(usage.get("tokens") or 0), tokens_limit),
        ("cost", float(usage.get("cost") or 0.0), cost_limit),
    ):
        if enabled and limit and used < limit and used >= limit * warn_ratio:
            warnings.append({"kind": kind, "used": used, "limit": limit,
                             "ratio": round(used / limit, 4),
                             "message": f"「{employee}」{kind} 已用 {used}/{limit}，接近上限。"})
    has_limits = any(
        policy.get(key) is not None
        for key in ("calls_limit", "tokens_limit", "cost_limit"))
    exceeds = enabled and bool(violations)
    period = period_or_none(policy.get("period")) or "day"
    now = datetime.now()
    start, end = _period_bounds(period, now)
    return {
        "employee": employee,
        "agent_id": id_or_none(agent_id) or "",
        "space_id": space,
        "policy": policy,
        "period_label": PERIOD_LABELS.get(period, period),
        "window": _window_key(period, now),
        "period_start": _iso(start),
        "next_reset_at": _iso(end),
        "usage": usage,
        "remaining": remaining,
        "exceeded": exceeds,
        "paused": exceeds,
        "state": "paused" if exceeds else ("warning" if warnings else "ok"),
        "warnings": warnings,
        "releases": active_releases,
        "suggested_limits": SUGGESTED_LIMITS,
        "default_limits": DEFAULT_LIMITS,
        "enforced": enabled and has_limits,
        "violations": violations if enabled else [],
        "notes": notes,
        "evaluations": evaluations,
        "store_error": "",
    }


def _resolve_space(agent_id: str, space_id: str) -> str:
    """Space 上下文：显式优先；agent_id 是 Bot 时按 Bot 当前 Space
    解析；解析不到如实 ''（未绑），不编造。"""
    space = id_or_none(space_id) or ""
    if space and space != "global":
        return space
    agent_id = id_or_none(agent_id) or ""
    if agent_id:
        try:
            from src.gateway.account_usage import _default_space_resolver

            return id_or_none(
                _default_space_resolver(agent_id)) or ""
        except Exception:  # noqa: BLE001
            return ""
    return ""


def _view_for(name: str, store: Optional[_Store] = None, agent_id: str = "", space_id: str = "", record: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """读取某员工的预算视图；未配置返回 ``configured=False`` 但默认上限已生效。"""
    store = store or _Store()
    if record is None:
        record = store.read_entry(name, agent_id)
    fields = _fields(record, _ENTRY_FIELDS)
    if fields is None:
        view = _evaluate(name, _empty_policy(), _poisoned_usage(),
                         agent_id=agent_id, space_id=space_id)
        view["configured"] = True
        view["window"] = _window_key("day")
        return view
    record = fields
    policy = _safe_policy(record.get("policy"))
    if policy is None:
        # 未配置即默认生效（Hughes 批准）：按每天 5 美元判定，
        # 已有用量记录（无 policy 的存量条目）照常累计判定。
        policy = _empty_policy()
        usage = _normalise_usage(record.get("usage"))
        if text_or_empty(record.get("window"), 32) != _window_key("day"):
            usage = _empty_usage()
        view = _evaluate(name, policy, usage, agent_id=agent_id,
                         space_id=_resolve_space(
                             agent_id,
                             space_id or id_or_none(record.get("space_id")) or ""),
                         releases=record.get("releases"))
        view["agent_id"] = (id_or_none(record.get("agent_id"))
                            or id_or_none(agent_id) or "")
        view["configured"] = False
        view["window"] = _window_key("day")
        return view
    policy = _normalise_policy({}, base=policy)
    usage = _normalise_usage(record.get("usage"))
    period = str(policy["period"])
    current = _window_key(period)
    if text_or_empty(record.get("window"), 32) != current:
        # 跨周期：读取时按 0 展示，下一次写入时把新周期落盘。
        usage = _empty_usage()
    view = _evaluate(name, policy, usage, agent_id=agent_id,
                     space_id=_resolve_space(agent_id, space_id or id_or_none(record.get("space_id")) or ""),
                     releases=record.get("releases"))
    view["agent_id"] = (id_or_none(record.get("agent_id"))
                        or id_or_none(agent_id) or "")
    view["configured"] = True
    view["window"] = current
    return view


# ─── 对外 API ──────────────────────────────────────────────────


def get_employee_budget(name: str, agent_id: str = "", space_id: str = "") -> Dict[str, Any]:
    """读取某员工的预算（含当期消耗、剩余额度、是否已超限）。"""
    return _view_for(_clean_name(name),
                     agent_id=_clean_id(agent_id, "agent_id"),
                     space_id=_clean_id(space_id, "space_id"))


@_locked
def set_employee_budget(name: str, patch: Dict[str, Any], agent_id: str = "", space_id: str = "") -> Dict[str, Any]:
    """设置/修改预算；``reset_usage=True`` 时把当期用量清零。"""
    employee = _clean_name(name)
    agent_id = _clean_id(agent_id, "agent_id")
    space_id = _clean_id(space_id, "space_id")
    if type(patch) is not dict:
        raise BudgetError("预算参数必须是一个对象。")
    patch_fields = shadow_fields_or_none(
        patch, _POLICY_FIELDS + ("reset_usage", "space_id"))
    if patch_fields is None:
        raise BudgetError("预算参数字段冲突。")
    patch = patch_fields
    if "space_id" in patch:
        _clean_id(patch.get("space_id"), "space_id")
    store = _Store()
    record = _fields(store.read_entry(employee, agent_id),
                     _ENTRY_FIELDS)
    if record is None:
        raise BudgetError("预算记录字段冲突，无法确认额度。")
    base = _safe_policy(record.get("policy"))
    previous_period = str((base or {}).get("period") or "day")
    policy = _normalise_policy(patch, base=base)
    usage = _normalise_usage(record.get("usage"))
    current = _window_key(policy["period"])
    if (
        parse_bool(patch.get("reset_usage"))
        or text_or_empty(record.get("window"), 32) != current
        or previous_period != policy["period"]
    ):
        usage = _empty_usage()
    entry = {
        "policy": policy,
        "window": current,
        "usage": usage,
        "releases": _clean_releases(record.get("releases")),
        "space_id": _resolve_space(
            agent_id, space_id or id_or_none(patch.get("space_id"))
            or id_or_none(record.get("space_id")) or ""),
        "updated_at": _iso(datetime.now()),
    }
    store.write_entry(employee, entry, agent_id=agent_id)
    return _view_for(employee, store, agent_id=agent_id,
                     space_id=entry["space_id"])


def delete_employee_budget(name: str, agent_id: str = "") -> bool:
    """移除某员工的显式预算（回到默认上限：每天 5 美元、单任务 1 美元）。"""
    return _Store().delete_entry(
        _clean_name(name), _clean_id(agent_id, "agent_id"))


def forget_employee_budget(name: str, agent_id: str = "") -> bool:
    """员工被删除时清掉预算，避免同名新员工继承旧额度。"""
    try:
        return delete_employee_budget(name, agent_id)
    except (BudgetError, BudgetStoreError) as exc:  # 清理失败不影响删除本身
        logger.warning("employee budget cleanup failed: %s",
                       type(exc).__name__)
        return False


def require_employee_budget(name: str, agent_id: str = "", space_id: str = "") -> Dict[str, Any]:
    """派活前的硬闸：超限抛 ``BudgetExceeded``，否则返回当前视图。

    预算表读不出来时**按"无法确认额度"拦下**（fail-closed），
    而不是放行——放行等于预算从来没生效。
    """
    try:
        employee = _clean_name(name)
        agent_id = _clean_id(agent_id, "agent_id")
        space_id = _clean_id(space_id, "space_id")
    except BudgetError as exc:
        # ci35: a container/non-str identity is a caller bug,
        # not a quota verdict (budget-check: BudgetError, never
        # repr-stored); only a string identity that cannot be
        # judged fails closed as exceeded below.
        if any(v is not None and type(v) is not str
               for v in (name, agent_id, space_id)):
            raise
        # Redteam-check-b: an unjudgeable employee identity
        # (homoglyph/reserved spelling) cannot confirm quota --
        # fail closed as exceeded, never wave the dispatch
        # through while settlement drops its usage.
        label = name if type(name) is str else ""
        view = {
            "employee": label[:_NAME_LIMIT],
            "configured": True,
            "policy": _empty_policy(),
            "usage": _empty_usage(),
            "remaining": {"calls": None, "tokens": None, "cost": None},
            "exceeded": True,
            "enforced": True,
            "violations": [{
                "kind": "identity_unjudgeable",
                "limit": None,
                "used": None,
                "message": str(exc),
            }],
            "notes": [],
            "evaluations": [],
            "space_id": "",
            "store_error": str(exc),
        }
        raise BudgetExceeded(label[:_NAME_LIMIT], view["violations"],
                             view) from exc
    try:
        view = _view_for(employee, agent_id=agent_id, space_id=space_id)
    except BudgetStoreError as exc:
        view = {
            "employee": employee,
            "configured": True,
            "policy": _empty_policy(),
            "usage": _empty_usage(),
            "remaining": {"calls": None, "tokens": None, "cost": None},
            "exceeded": True,
            "enforced": True,
            "violations": [
                {
                    "kind": "store_unreadable",
                    "limit": None,
                    "used": None,
                    "message": f"{exc}",
                }
            ],
            "notes": [],
            "evaluations": [],
            "space_id": space_id,
            "store_error": str(exc),
        }
        raise BudgetExceeded(employee, view["violations"], view) from exc
    if view.get("exceeded"):
        raise BudgetExceeded(employee, list(view["violations"]), view)
    return view


@_locked
def record_goal_usage(name: str, usage: Optional[Dict[str, Any]], agent_id: str = "", space_id: str = "") -> Optional[Dict[str, Any]]:
    """目标执行结束后结算用量；未配置员工按默认上限建账累计。

    返回结算后的视图；结算失败返回 ``None``（调用方不打断业务）。
    """
    # Same canonical identity as require/set (redteam-check-b):
    # human:/fullwidth spellings settle into alice's bucket, a
    # homoglyph/reserved name settles nowhere and require has
    # already refused the dispatch fail-closed.
    try:
        employee = _clean_name(name)
    except BudgetError:
        return None
    agent_id = id_or_none(agent_id)
    space_id = id_or_none(space_id)
    if agent_id is None or space_id is None:
        return None
    store = _Store()
    try:
        record = _fields(store.read_entry(employee, agent_id),
                         _ENTRY_FIELDS)
    except BudgetStoreError as exc:
        logger.error("evt=employee_budget_settle_failed employee=%s error=%s", employee, exc)
        return None
    if record is None:
        logger.error("evt=employee_budget_settle_failed employee=%s error=field_conflict", employee)
        return None
    policy = _safe_policy(record.get("policy")) or _empty_policy()
    period = str(policy.get("period") or "day")
    current = _window_key(period)
    usage_state = _normalise_usage(record.get("usage"))
    if text_or_empty(record.get("window"), 32) != current:
        usage_state = _empty_usage()

    snapshot = usage if type(usage) is dict else {}
    snap = shadow_fields_or_none(snapshot, _SNAPSHOT_FIELDS) or {}
    raw_calls = _snapshot_count(snap.get("calls"))
    tokens = _snapshot_count(snap.get("total_tokens"))
    cost, complete, unknown_calls = _cost_for_usage(snapshot)
    source = "provider"
    calls = raw_calls
    if calls <= 0:
        # provider 没上报用量（Mock/异常路径）时，按"派发即 1 次调用"兜底。
        # 这是保守估计，不是真实 token 数，也不冒充真实值：
        # 只为保证次数上限在没有上报的链路上仍然会被触发。
        calls = 1
        source = "dispatch"

    merged_complete = usage_state.get("cost_complete") is True and complete
    scored = _empty_usage()
    scored["calls"] = int(usage_state.get("calls") or 0) + max(0, calls)
    scored["tokens"] = int(usage_state.get("tokens") or 0) + max(0, tokens)
    scored["cost"] = round(float(usage_state.get("cost") or 0.0) + (cost if math.isfinite(cost) and cost > 0 else 0.0), 6)
    scored["cost_complete"] = merged_complete
    scored["cost_unknown_calls"] = int(usage_state.get("cost_unknown_calls") or 0) + unknown_calls
    scored["last_source"] = source
    scored["updated_at"] = _iso(datetime.now())

    entry = {
        "policy": policy,
        "window": current,
        "usage": scored,
        "releases": _clean_releases(record.get("releases")),
        "space_id": _resolve_space(
            agent_id, space_id
            or id_or_none(record.get("space_id")) or ""),
        "updated_at": _iso(datetime.now()),
    }
    try:
        store.write_entry(employee, entry, agent_id=agent_id)
    except BudgetStoreError as exc:
        # 结算失败必须显式告警：这段用量没有计入，上限会偏松。
        logger.error("evt=employee_budget_settle_failed employee=%s error=%s", employee, exc)
        return None
    return _evaluate(employee, policy, scored, agent_id=agent_id,
                     space_id=entry["space_id"],
                     releases=entry.get("releases")) | {"configured": True}


def backfill_budget_agent_ids(*, bots=(), employees=(),
                              path: Optional[str] = None) -> Dict[str, Any]:
    """存量预算名键迁到不可变 Agent ID 键（身份再收敛）。

    唯一名解析（Bot id 优先、其次 employee 稳定 id）才迁；重名/
    无此人/目标键已存在（碰撞）跳过计数，绝不覆盖、绝不删数据——
    迁键是整条搬移并保留 employee_name 旧名可读。有变更才整文件
    备份，回滚用 :func:`rollback_budget_agent_backfill`。幂等。
    """
    from src.workbench.agent_identity import backup_file, canonical_agent_id

    if type(bots) not in (list, tuple) or \
            type(employees) not in (list, tuple):
        raise BudgetError("bots/employees 必须是列表。")
    store = _Store(path)
    bots = list(bots)[:100_000]
    employees = list(employees)[:100_000]
    with _PROCESS_WRITE_LOCK:
        with store._lock:
            document = store._load()
            entries = document["employees"]
            result: Dict[str, Any] = {
                "backup_path": None,
                "updated": 0,
                "skipped_ambiguous": 0,
                "skipped_unknown": 0,
                "skipped_collision": 0,
            }
            plan = []
            planned_targets = set()
            for key, record in list(entries.items()):
                if type(record) is not dict:
                    continue
                record = _fields(record, _ENTRY_FIELDS)
                if record is None:
                    result["skipped_unknown"] += 1
                    continue
                existing_id = id_or_none(record.get("agent_id"))
                if existing_id is None:
                    result["skipped_unknown"] += 1
                    continue
                if existing_id and key == existing_id:
                    continue
                name = (text_or_empty(record.get("employee_name"),
                                      _NAME_LIMIT)
                        or text_or_empty(key, _NAME_LIMIT))
                if existing_id:
                    agent_id = existing_id
                else:
                    resolution = canonical_agent_id(
                        name, bots=bots, employees=employees
                    )
                    if resolution.ambiguous:
                        result["skipped_ambiguous"] += 1
                        continue
                    if not resolution.agent_id:
                        result["skipped_unknown"] += 1
                        continue
                    agent_id = id_or_none(resolution.agent_id)
                    if not agent_id:
                        result["skipped_unknown"] += 1
                        continue
                if agent_id == key:
                    continue
                if agent_id in entries or \
                        agent_id in planned_targets:
                    result["skipped_collision"] += 1
                    continue
                planned_targets.add(agent_id)
                plan.append((key, agent_id, name))
            if not plan:
                return result
            result["backup_path"] = backup_file(store.path)
            for key, agent_id, name in plan:
                record = entries.pop(key)
                record["agent_id"] = agent_id
                record.setdefault("employee_name", name)
                entries[agent_id] = record
                result["updated"] += 1
            store._write(document)
            return result


def rollback_budget_agent_backfill(backup_path: str,
                                   path: Optional[str] = None) -> None:
    """回滚预算迁键：整文件恢复备份（备份保留不删）。"""
    from src.workbench.agent_identity import rollback_file

    store = _Store(path)
    judged = backup_path_or_none(store.path, backup_path)
    if judged is None:
        raise BudgetError("回滚备份不合法，本次回滚没有执行。")
    try:
        _Store(judged)._load()
    except BudgetStoreError as exc:
        raise BudgetError(
            "回滚备份不是有效的预算表，本次回滚没有执行。") from exc
    with _PROCESS_WRITE_LOCK:
        with store._lock:
            rollback_file(store.path, judged)


# ─── 花费硬闸：放行 / 单任务封顶 / 总览（同一预算表，不造第二账本） ───

def _clean_releases(releases: Any) -> List[Dict[str, Any]]:
    """Stored release rows cleaned before re-persisting."""
    if type(releases) not in (list, tuple):
        return []
    out = []
    # Garbage prefix rows must not mask real releases past
    # the row cap: bounded scan, output cap unchanged
    # (budget-check-h).
    for raw in list(releases)[:100_000]:
        row = judged_release_row(raw)
        if row is not None:
            out.append(row)
            if len(out) >= MAX_RELEASE_ROWS:
                break
    return out


def _active_releases(releases: Any) -> List[Dict[str, Any]]:
    now = datetime.now()
    out = []
    if type(releases) not in (list, tuple):
        return out
    for raw in list(releases)[:100_000]:
        if len(out) >= MAX_RELEASE_ROWS:
            break
        r = judged_release_row(raw)
        if r is None:
            continue
        try:
            expires = datetime.fromisoformat(r["expires_at"])
        except ValueError:
            continue
        if expires.tzinfo is not None:
            # 存量 naive 是本地时间口径；aware 行折回本地 naive 再比，
            # 否则 aware/naive 相减崩掉整个预算判定面。
            expires = expires.astimezone().replace(tzinfo=None)
        if now < expires <= now + timedelta(hours=MAX_RELEASE_HOURS):
            out.append(r)
    return out


@_locked
def grant_employee_budget_release(name: str, *, extra_cost: float = 0.0,
                                  extra_calls: int = 0, extra_tokens: int = 0,
                                  hours: float = 24.0, reason: str = "",
                                  agent_id: str = "") -> Dict[str, Any]:
    """到线暂停后由 Hughes 放行：追加临时额度（默认 24 小时），留痕。"""
    employee = _clean_name(name)
    agent_id = _clean_id(agent_id, "agent_id")
    try:
        grant = release_grant(extra_cost, extra_calls, extra_tokens,
                              hours, reason)
    except ValueError as exc:
        raise BudgetError(f"放行额度不合法：{exc}") from exc
    store = _Store()
    record = _fields(store.read_entry(employee, agent_id),
                     _ENTRY_FIELDS)
    if record is None:
        raise BudgetError("预算记录字段冲突，无法确认额度。")
    if _safe_policy(record.get("policy")) is None:
        # 默认上限同样会暂停：放行时把默认策略一并落盘。
        record = {**record, "policy": _empty_policy(),
                  "window": _window_key("day"),
                  "usage": _normalise_usage(record.get("usage"))}
    now = datetime.now()
    release = {
        "extra_cost": grant["extra_cost"],
        "extra_calls": grant["extra_calls"],
        "extra_tokens": grant["extra_tokens"],
        "reason": grant["reason"],
        "granted_at": _iso(now),
        "expires_at": _iso(now + timedelta(hours=grant["hours"])),
    }
    active = _active_releases(record.get("releases"))
    if len(active) >= MAX_RELEASE_ROWS:
        raise BudgetError(
            "有效放行记录已满，本次放行没有生效；"
            "请等旧放行过期后再放行。")
    entry = dict(record)
    entry["releases"] = active + [release]
    entry["updated_at"] = _iso(now)
    store.write_entry(employee, entry, agent_id=agent_id)
    return get_employee_budget(employee, agent_id=agent_id)


def _task_record(store: _Store, task_id: str) -> Dict[str, Any]:
    doc = store._load()
    tasks = doc.get("tasks") if type(doc.get("tasks")) is dict else {}
    # A shadow-spelled task key is this task's usage, never a
    # fresh bucket beside it; two shadow rows are ambiguity
    # (budget-check-k, mirroring employee _find_key).
    matches = [rec for key, rec in tasks.items()
               if task_id_or_none(key) == task_id]
    if len(matches) > 1:
        raise BudgetStoreError(
            "预算表里同一任务有多条记录，无法确认额度。")
    rec = matches[0] if matches else {}
    return rec if type(rec) is dict else {}


def _write_task(store: _Store, task_id: str, record: Dict[str, Any]) -> None:
    with _PROCESS_WRITE_LOCK:
        with store._lock:
            doc = store._load()
            tasks = doc.get("tasks") if type(doc.get("tasks")) is dict else {}
            for key in list(tasks):
                if key != task_id and task_id_or_none(key) == task_id:
                    del tasks[key]
            tasks[task_id] = record
            doc["tasks"] = tasks
            store._write(doc)


def _clean_task_id(task_id: Any) -> str:
    tid = task_id_or_none(task_id)
    if tid is None:
        raise BudgetError("task_id 必须是单行文本且不能为空。")
    return tid


@_locked
def set_task_budget(task_id: str, patch: Dict[str, Any], *,
                    employee: str = "", agent_id: str = "",
                    space_id: str = "") -> Dict[str, Any]:
    """单任务封顶：显式 patch 优先，缺项继承员工 policy 的 task_* 上限。"""
    tid = _clean_task_id(task_id)
    if employee:
        employee = _clean_name(employee)
    agent_id = _clean_id(agent_id, "agent_id")
    space_id = _clean_id(space_id, "space_id")
    if patch is not None and type(patch) is not dict:
        raise BudgetError("预算参数必须是一个对象。")
    store = _Store()
    base: Dict[str, Any] = {}
    if employee:
        emp_fields = _fields(store.read_entry(employee, agent_id),
                             _ENTRY_FIELDS) or {}
        pol = _safe_policy(emp_fields.get("policy"))
        if pol is not None:
            for src, dst in (("task_calls_limit", "calls_limit"),
                             ("task_tokens_limit", "tokens_limit"),
                             ("task_cost_limit", "cost_limit")):
                # 显式 null 是用户定的不限，同样继承，不被默认覆盖。
                if src in pol:
                    base[dst] = pol[src]
            if pol.get("warn_ratio"):
                base["warn_ratio"] = pol["warn_ratio"]
            if "enabled" in pol:
                base["enabled"] = pol["enabled"]
    rec = _fields(_task_record(store, tid), _TASK_ENTRY_FIELDS)
    if rec is None:
        raise BudgetError("任务预算记录字段冲突，无法确认额度。")
    # 顺序：默认 1 美元 < 任务存量 < 员工现行 task_*（调高员工
    # 单任务上限后重试即按新上限）< 本次显式 patch。
    policy = _normalise_policy(
        patch or {}, task=True,
        base={**_empty_policy(task=True),
              **(_safe_policy(rec.get("policy"), task=True) or {}),
              **base})
    entry = {"task_id": tid, "employee": employee, "agent_id": agent_id,
             "space_id": space_id, "policy": policy,
             "usage": _normalise_usage(rec.get("usage")),
             "releases": _clean_releases(rec.get("releases")),
             "updated_at": _iso(datetime.now())}
    _write_task(store, tid, entry)
    return get_task_budget(tid)


def _task_view(tid: str, rec: Dict[str, Any]) -> Dict[str, Any]:
    fields = _fields(rec, _TASK_ENTRY_FIELDS)
    if fields is None:
        view = _evaluate(tid, _empty_policy(task=True),
                         _poisoned_usage())
        view.update({"task_id": tid, "configured": True,
                     "employee": ""})
        return view
    rec = fields
    if not rec:
        # 未配置即默认单任务 1 美元生效（Hughes 批准）。
        view = _evaluate(tid, _empty_policy(task=True), _empty_usage())
        view.update({"task_id": tid, "configured": False, "employee": ""})
        return view
    view = _evaluate(tid, _safe_policy(rec.get("policy"), task=True)
                     or _empty_policy(task=True),
                     _normalise_usage(rec.get("usage")),
                     agent_id=id_or_none(rec.get("agent_id")) or "",
                     space_id=id_or_none(rec.get("space_id")) or "",
                     releases=rec.get("releases"))
    view.update({"task_id": tid, "configured": True,
                 "employee": text_or_empty(
                     rec.get("employee"), _NAME_LIMIT)})
    return view


def get_task_budget(task_id: str) -> Dict[str, Any]:
    tid = _clean_task_id(task_id)
    return _task_view(tid, _task_record(_Store(), tid))


def require_task_budget(task_id: str) -> Dict[str, Any]:
    """单任务硬闸：到线抛 BudgetExceeded（暂停），放行后继续。"""
    try:
        view = get_task_budget(task_id)
    except BudgetStoreError as exc:
        tid = _clean_task_id(task_id)
        view = _evaluate(tid, _empty_policy(task=True),
                         _poisoned_usage())
        view.update({"task_id": tid, "configured": True,
                     "employee": "", "store_error": str(exc)})
        raise BudgetExceeded(tid, list(view["violations"]),
                             view) from exc
    if view.get("exceeded"):
        raise BudgetExceeded(str(task_id), list(view["violations"]), view)
    return view


@_locked
def record_task_usage(task_id: str, usage: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    tid = _clean_task_id(task_id)
    store = _Store()
    rec = _fields(_task_record(store, tid), _TASK_ENTRY_FIELDS)
    if rec is None:
        return None
    if not rec:
        rec = {"task_id": tid, "employee": "", "agent_id": "",
               "space_id": "", "policy": _empty_policy(task=True),
               "usage": _empty_usage(), "releases": []}
    snapshot = usage if type(usage) is dict else {}
    snap = shadow_fields_or_none(snapshot, _SNAPSHOT_FIELDS) or {}
    cost, complete, unknown = _cost_for_usage(snapshot)
    state = _normalise_usage(rec.get("usage"))
    calls = _snapshot_count(snap.get("calls")) or 1
    state["calls"] += max(0, calls)
    state["tokens"] += _snapshot_count(snap.get("total_tokens"))
    state["cost"] = round(float(state["cost"]) + (cost if math.isfinite(cost) and cost > 0 else 0.0), 6)
    state["cost_complete"] = state["cost_complete"] is True and complete
    state["cost_unknown_calls"] += unknown
    state["updated_at"] = _iso(datetime.now())
    rec["usage"] = state
    rec["updated_at"] = _iso(datetime.now())
    _write_task(store, tid, rec)
    return get_task_budget(tid)


@_locked
def grant_task_budget_release(task_id: str, *, extra_cost: float = 0.0,
                              extra_calls: int = 0, extra_tokens: int = 0,
                              hours: float = 24.0, reason: str = "") -> Dict[str, Any]:
    tid = _clean_task_id(task_id)
    store = _Store()
    rec = _fields(_task_record(store, tid), _TASK_ENTRY_FIELDS)
    if rec is None:
        raise BudgetError("任务预算记录字段冲突，无法确认额度。")
    if not rec:
        rec = {"task_id": tid, "employee": "", "agent_id": "",
               "space_id": "", "policy": _empty_policy(task=True),
               "usage": _empty_usage(), "releases": []}
    try:
        grant = release_grant(extra_cost, extra_calls, extra_tokens,
                              hours, reason)
    except ValueError as exc:
        raise BudgetError(f"放行额度不合法：{exc}") from exc
    now = datetime.now()
    active = _active_releases(rec.get("releases"))
    if len(active) >= MAX_RELEASE_ROWS:
        raise BudgetError(
            "有效放行记录已满，本次放行没有生效；"
            "请等旧放行过期后再放行。")
    rec["releases"] = active + [{
        "extra_cost": grant["extra_cost"],
        "extra_calls": grant["extra_calls"],
        "extra_tokens": grant["extra_tokens"],
        "reason": grant["reason"], "granted_at": _iso(now),
        "expires_at": _iso(now + timedelta(hours=grant["hours"]))}]
    _write_task(store, tid, rec)
    return get_task_budget(tid)


def spend_gate_summary() -> Dict[str, Any]:
    """设置/用量总览：员工与任务的接近提醒/暂停清单（同一预算表）。

    One store load for the whole summary: evaluating each
    row through the public getters reloaded (and re-parsed)
    the store once per employee (budget-check-f probe)."""
    store = _Store()
    doc = store._load()
    employees, tasks = [], []
    employee_rows = list((doc.get("employees") or {}).items())
    truncated = len(employee_rows) > MAX_SUMMARY_ROWS
    seen_employees = set()
    for key, rec in employee_rows[:MAX_SUMMARY_ROWS]:
        if type(rec) is not dict:
            continue
        fields = _fields(rec, _ENTRY_FIELDS)
        name = (text_or_empty((fields or {}).get("employee_name"),
                              _NAME_LIMIT)
                or text_or_empty(key, _NAME_LIMIT))
        if not name or name in seen_employees:
            continue
        seen_employees.add(name)
        # Unconfigured rows judge on the default limit too:
        # a paused default employee belongs in the summary
        # (budget-check-k).
        try:
            view = _view_for(
                name, store,
                agent_id=id_or_none((fields or {}).get("agent_id"))
                or "",
                record=rec)
        except BudgetStoreError:
            continue
        if view.get("warnings") or view.get("paused"):
            employees.append({"employee": name, "state": view["state"],
                              "warnings": view["warnings"],
                              "violations": view["violations"]})
    tasks_doc = doc.get("tasks") if type(doc.get("tasks")) is dict else {}
    task_rows = list(tasks_doc.items())
    truncated = truncated or len(task_rows) > MAX_SUMMARY_ROWS
    seen_tasks = set()
    for tid, rec in task_rows[:MAX_SUMMARY_ROWS]:
        judged_tid = task_id_or_none(tid)
        if judged_tid is None or type(rec) is not dict \
                or judged_tid in seen_tasks:
            continue
        seen_tasks.add(judged_tid)
        view = _task_view(judged_tid, rec)
        if view.get("warnings") or view.get("paused"):
            tasks.append({"task_id": judged_tid, "state": view["state"],
                          "warnings": view["warnings"],
                          "violations": view["violations"]})
    return {"employees": employees, "tasks": tasks,
            "truncated": truncated,
            "suggested_limits": SUGGESTED_LIMITS,
            "default_limits": DEFAULT_LIMITS}


__all__ = [
    "BudgetError",
    "BudgetExceeded",
    "BudgetStoreError",
    "PERIODS",
    "PERIOD_LABELS",
    "default_path",
    "delete_employee_budget",
    "forget_employee_budget",
    "get_employee_budget",
    "record_goal_usage",
    "require_employee_budget",
    "set_employee_budget",
    "backfill_budget_agent_ids",
    "rollback_budget_agent_backfill",
    "SUGGESTED_LIMITS", "DEFAULT_LIMITS", "grant_employee_budget_release",
    "set_task_budget", "get_task_budget", "require_task_budget",
    "record_task_usage", "grant_task_budget_release", "spend_gate_summary",
]
