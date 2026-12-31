"""账号用量账本：按 ``key_owner`` 记账单，按实际 ``actor`` 记用量。

设计约束（``docs/account-hierarchy.md`` §7）：

* 一次模型调用写**一行**，同时带 ``actor``（真实调用者）与 ``key_owner``
  （实际消耗额度的账号）；两个维度都从同一行聚合，不产生两套口径。
* 根账号看整棵子树（含调用者身份）；
* 普通账号只看到"自己的 Key 被消耗了多少"，**不返回调用者身份**——即使
  这次调用是主账号借用的，也只体现在额度消耗上。
"""
from __future__ import annotations

import logging
import os
import sqlite3
import threading
from typing import Any, Dict, Iterable, List, Optional

from ..common.data_paths import data_store_path
from ..common.sqlite_connection import (
    connect_sqlite, connect_sqlite_backup_target, connect_sqlite_readonly)
from ..common.principal_names import normalize_principal
from ..common.usage_value import (
    MAX_USAGE_ID_CHARS,
    MAX_USAGE_MODEL_CHARS,
    MAX_USAGE_REASONING_CHARS,
    MAX_USAGE_ROUTE_CHARS,
    cache_within_input,
    stored_estimated,
    stored_tokens,
    stored_usage_text,
    usage_days_or_none,
    usage_id_set_or_none,
    usage_label_or_none,
    usage_space_or_none,
)


def _token_expr(column: str) -> str:
    """Per-row stored-token cleaning, SQL twin of
    ``usage_value.stored_tokens``: only true numbers in
    [0, 1e12] count, truncated toward zero, garbage reads 0."""
    return (
        "(CASE WHEN typeof(" + column + ") IN "
        "('integer','real') AND " + column + " > 0 THEN "
        "CAST(MIN(" + column + ", 1000000000000) AS INTEGER) "
        "ELSE 0 END)")


def _token_sum(column: str) -> str:
    """SQL SUM over stored tokens, garbage rows contribute 0.

    Bare SUM crashed on integer overflow (huge stored rows)
    and text/blob rows poisoned totals; per-row cleaning is
    ``_token_expr``.
    """
    return "COALESCE(SUM(" + _token_expr(column) + "), 0)"


def _clamped_cache_sums() -> "tuple[str, str]":
    """SQL SUMs of per-row clamped cache legs.

    Twin of ``usage_value.cache_within_input`` applied per row
    (read clamped to input, then write to the remainder) so a
    (route, model) aggregate prices exactly like the per-row
    replay without one TS judge call per ledger row.
    """
    tokens_in = _token_expr("tokens_in")
    read = "MIN(" + _token_expr("tokens_cache_read") + ", " + tokens_in + ")"
    write = ("MIN(" + _token_expr("tokens_cache_write") + ", "
             + tokens_in + " - " + read + ")")
    return ("COALESCE(SUM(" + read + "), 0)",
            "COALESCE(SUM(" + write + "), 0)")


def _scope_owners(owners):
    # Normalize BEFORE label judgement: " human:alice " is
    # alice, but the label judge drops the human: spelling
    # outright, so judging first emptied the owner set and
    # the summary matched nothing (ci33-skill). Reserved
    # spellings (role:admin) still drop in the label judge
    # after normalization.
    if owners is None:
        return None
    if type(owners) is str:
        items = [owners]
    elif type(owners) in (list, tuple, set, frozenset):
        items = []
        for index, item in enumerate(owners):
            if index >= 100000:
                break
            items.append(item)
    else:
        return ()
    raw = usage_id_set_or_none(
        [normalize_principal(item) for item in items])
    return tuple(dict.fromkeys(raw or ()))


def _space_filter(space_id):
    """(clause-ready space or None, invalid flag)."""
    if space_id is None:
        return None, False
    space = usage_space_or_none(space_id)
    if space is None or not space:
        # Invalid or 'global': not a real Space, match nothing
        # rather than a repr/corrupt row.
        return "", True
    return space, False


logger = logging.getLogger(__name__)

_ENV_DB = "JARVIS_ACCOUNT_USAGE_DB"
#: 页面/API 共用一句人话，避免"未定价 = 0 元"的误读。
BUDGET_GUARD_NOTE = (
    "未定价模型只统计用量、不参与预算拦截：成本未知，既不会被当成 0 元放行，"
    "也不会因为缺少价格而被拒绝。"
)
_SCHEMA = """
CREATE TABLE IF NOT EXISTS account_usage_events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at    TEXT NOT NULL,
    actor         TEXT NOT NULL,
    key_owner     TEXT NOT NULL,
    model         TEXT NOT NULL DEFAULT '',
    tokens_in     INTEGER NOT NULL DEFAULT 0,
    tokens_out    INTEGER NOT NULL DEFAULT 0,
    estimated     INTEGER NOT NULL DEFAULT 1,
    session_id    TEXT NOT NULL DEFAULT '',
    correlation_id TEXT NOT NULL DEFAULT '',
    space_id      TEXT NOT NULL DEFAULT '',
    legacy_registered_at TEXT
)
"""
_lock = threading.Lock()
_initialised: Dict[str, bool] = {}
# 记账写入健康度：调用方（chat / readiness）必须能感知"用量行没写成"，
# 而不是只在日志里留下一条 warning 就让计费数据悄悄缺行。
_health_lock = threading.Lock()
_failures_total = 0
_consecutive_failures = 0
_last_error: Optional[str] = None
_last_error_at: Optional[float] = None


def _note_write_failure(exc: BaseException) -> None:
    import time

    global _failures_total, _consecutive_failures, _last_error, _last_error_at
    with _health_lock:
        _failures_total += 1
        _consecutive_failures += 1
        _last_error = f"{type(exc).__name__}: {exc}"
        _last_error_at = time.time()


def _note_write_success() -> None:
    global _consecutive_failures
    with _health_lock:
        _consecutive_failures = 0


def usage_health() -> Dict[str, Any]:
    """返回账本写入健康度（readiness / 诊断消费）。

    ``consecutive_failures`` 表示**当前仍在失败**；为 0 而
    ``failures_total`` 非 0 只说明历史上出现过失败、现已恢复。
    """
    with _health_lock:
        return {
            "path": db_path(),
            "failures_total": _failures_total,
            "consecutive_failures": _consecutive_failures,
            "last_error": _last_error,
            "last_error_at": _last_error_at,
        }


def db_path() -> str:
    """用量账本落盘路径：``JARVIS_ACCOUNT_USAGE_DB`` > ``JARVIS_WORKSPACE_ROOT``
    > ``JARVIS_DATA_DIR`` > ``data/account_usage.sqlite3``。"""
    return data_store_path("account_usage.sqlite3", env_var=_ENV_DB, workspace=True)


def _connect() -> sqlite3.Connection:
    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(path, timeout=10)
    connection.row_factory = sqlite3.Row
    if not _initialised.get(path):
        connection.execute(_SCHEMA)
        # 第二季 V9：route_grade 列（路由分级落盘，老库自动补列；先例同
        # workbench bots 表的 avatar_url 补列）。DEFAULT '' = 未分级/旧行。
        columns = {
            str(row[1]) for row in connection.execute(
                "PRAGMA table_info(account_usage_events)"
            ).fetchall()
        }
        if "route_grade" not in columns:
            connection.execute(
                "ALTER TABLE account_usage_events "
                "ADD COLUMN route_grade TEXT NOT NULL DEFAULT ''"
            )
        # 第三季 S3-3：reasoning 列（本行调用实际带上的推理深度参数标签，
        # 如 ``openai:reasoning_effort=high``；'' = 未带。先例同 route_grade。）
        if "reasoning" not in columns:
            connection.execute(
                "ALTER TABLE account_usage_events "
                "ADD COLUMN reasoning TEXT NOT NULL DEFAULT ''"
            )
        # S3-3 A1：key_id 列（实际消耗的那把 Key 的模型配置 id），让账本能
        # 按 Key 归集花费/最后使用时间，支撑 Key 级限额。DEFAULT '' = 旧行/
        # 未归属到具体 Key 的调用。
        if "key_id" not in columns:
            connection.execute(
                "ALTER TABLE account_usage_events "
                "ADD COLUMN key_id TEXT NOT NULL DEFAULT ''"
            )
        # S3-5 四元记账：缓存读/写 token 两列（厂商 usage 实际返回才非零，
        # 老行 DEFAULT 0 = 当时未记缓存量，不是「确认没命中」）。迁移口径
        # 与 route_grade/reasoning/key_id 先例一致：补列不回填、不报错。
        for cache_column in ("tokens_cache_read", "tokens_cache_write"):
            if cache_column not in columns:
                connection.execute(
                    "ALTER TABLE account_usage_events "
                    f"ADD COLUMN {cache_column} INTEGER NOT NULL DEFAULT 0"
                )
        # 按 correlation_id 查重（同一轮对话只允许一行用量）；非唯一索引，
        # 兼容历史库里可能已存在的重复行，不在打开库时让迁移失败。
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_usage_correlation "
            "ON account_usage_events(correlation_id)"
        )
        # R2 修复：usage 汇总按 key_owner 过滤/分组、成员视角按 actor 过滤，
        # 两列原先都无索引，大账本下只能全表扫。IF NOT EXISTS 兼容既有库，
        # 补索引不改数据、迁移安全。
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_usage_key_owner "
            "ON account_usage_events(key_owner)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_usage_actor "
            "ON account_usage_events(actor)"
        )
        # Core-fusion batch2 B: space_id 列（用量归属 Space）+
        # legacy_registered_at（global_legacy 认领登记）。旧行
        # space_id='' = 归属未定，以本次迁移时刻登记，30 天认领
        # 窗口从登记起算（global_legacy 口径，逾期默认不可见、
        # 绝不删）；归属判定/认领走 migrate_usage_to_space /
        # claim_legacy_usage。alembic 008 同步版本化。
        if "space_id" not in columns:
            connection.execute(
                "ALTER TABLE account_usage_events "
                "ADD COLUMN space_id TEXT NOT NULL DEFAULT ''"
            )
        if "legacy_registered_at" not in columns:
            connection.execute(
                "ALTER TABLE account_usage_events "
                "ADD COLUMN legacy_registered_at TEXT"
            )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_usage_space "
            "ON account_usage_events(space_id)"
        )
        from src._time import utc_now

        connection.execute(
            "UPDATE account_usage_events SET legacy_registered_at = ? "
            "WHERE space_id = '' AND (legacy_registered_at IS NULL "
            "OR legacy_registered_at = '')",
            (utc_now().isoformat(),),
        )
        connection.commit()
        _initialised[path] = True
    return connection


def record_usage(
    *,
    actor: str,
    key_owner: Optional[str],
    model: str,
    tokens_in: int,
    tokens_out: int,
    session_id: str = "",
    correlation_id: str = "",
    estimated: bool = True,
    route_grade: str = "",
    reasoning: str = "",
    key_id: str = "",
    tokens_cache_read: int = 0,
    tokens_cache_write: int = 0,
    space_id: str = "",
) -> bool:
    """写一条用量事件。失败只记日志，**不阻断**对话主链路。

    ``space_id`` 是本次调用所属 Space 的不可变 id；无 Space 上下文
    如实写 ``''``（global_legacy，写入时刻登记认领窗口），绝不编造
    归属。``'global'`` 不是 Space id（只代表当前 Space 内共享），
    归一为 legacy 防假归属。
    """
    actor_id = normalize_principal(actor)
    if key_owner is None or (isinstance(key_owner, str)
                             and not key_owner.strip()):
        owner_id = actor_id
    else:
        # A garbage key_owner used to fall back to the actor,
        # silently re-attributing the bill; refuse instead.
        owner_id = normalize_principal(key_owner)
    from ..common.limit_value import token_limit_or_none

    tokens = [token_limit_or_none(v) for v in (
        tokens_in, tokens_out,
        0 if tokens_cache_read is None else tokens_cache_read,
        0 if tokens_cache_write is None else tokens_cache_write)]
    labels = [
        usage_label_or_none(model, MAX_USAGE_MODEL_CHARS),
        usage_label_or_none(session_id, MAX_USAGE_ID_CHARS),
        usage_label_or_none(correlation_id, MAX_USAGE_ID_CHARS),
        usage_label_or_none(route_grade, MAX_USAGE_ROUTE_CHARS),
        usage_label_or_none(reasoning, MAX_USAGE_REASONING_CHARS),
        usage_label_or_none(key_id, MAX_USAGE_ID_CHARS),
    ]
    space = usage_space_or_none(space_id)
    if (not actor_id or not owner_id or space is None
            or any(v is None for v in tokens)
            or any(v is None for v in labels)
            or not isinstance(estimated, bool)):
        _note_write_failure(
            ValueError("usage row rejected: invalid shape"))
        logger.error("account usage row rejected: invalid shape")
        return False
    (model_label, session_label, correlation, route_label,
     reasoning_label, key_label) = labels
    cache_read, cache_write = cache_within_input(
        tokens[0], tokens[2], tokens[3])
    try:
        from src._time import utc_now

        with _lock, _connect() as connection:
            # 跨进程幂等：查重与插入必须在同一写事务内。进程内
            # ``_lock`` 只串行化同进程线程；两进程并发时各自 SELECT
            # 都看不到对方未提交行、双双 INSERT 重复计费行
            # （2026-12-25 双进程实测 2 行）。BEGIN IMMEDIATE 先取
            # SQLite 写锁（busy timeout 10s 内排队），后到者在事务
            # 内查重必然命中先到者已提交行。无 correlation 也走
            # 同一事务，口径单一不分叉。
            connection.execute("BEGIN IMMEDIATE")
            if correlation:
                # 幂等写入：同一 correlation_id 只允许一行。重复记账会直接
                # 多扣费，因此这里在**写入前**按 correlation 查重，而不是
                # 把重复行留给上层去猜。
                exists = connection.execute(
                    "SELECT 1 FROM account_usage_events "
                    "WHERE correlation_id = ? LIMIT 1",
                    (correlation,),
                ).fetchone()
                if exists is not None:
                    logger.warning(
                        "duplicate usage row skipped (correlation_id=%s)", correlation
                    )
                    return True
            connection.execute(
                "INSERT INTO account_usage_events "
                "(created_at, actor, key_owner, model, tokens_in, tokens_out, "
                " estimated, session_id, correlation_id, route_grade, reasoning, key_id, "
                " tokens_cache_read, tokens_cache_write, space_id, "
                " legacy_registered_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    utc_now().isoformat(),
                    actor_id,
                    owner_id,
                    model_label,
                    tokens[0],
                    tokens[1],
                    1 if estimated else 0,
                    session_label,
                    correlation,
                    route_label,
                    reasoning_label,
                    key_label,
                    cache_read,
                    cache_write,
                    space,
                    None if space else utc_now().isoformat(),
                ),
            )
        _note_write_success()
        return True
    except Exception as exc:  # noqa: BLE001
        # 计费行缺失是数据完整性问题，不能降级成 warning 后被静默忽略。
        _note_write_failure(exc)
        logger.error("could not record account usage: %s", exc)
        return False


def _price_table(models: Iterable[str]) -> Dict[str, float]:
    """按模型注册表/价格配置给出每 1K token 价格；没有价格的不进表。

    与成本护栏使用同一个数据源（``ModelRegistry.estimated_cost_per_1k``），
    因此页面显示的"已计入/未计入"与拦截行为不会互相矛盾。
    """
    table: Dict[str, float] = {}
    wanted = [str(model or "") for model in models]
    wanted = [model for model in wanted if model]
    if not wanted:
        return table
    try:
        from src.models.registry import get_model_registry

        registry = get_model_registry()
    except Exception:  # noqa: BLE001 - 注册表不可用时按"全部未定价"如实展示
        logger.warning("model registry unavailable; usage costs will be unknown", exc_info=True)
        return table
    for model in dict.fromkeys(wanted):
        metadata = registry.get_model(model)
        if metadata is None:
            continue
        from src.common.money_amount import finite_nonnegative
        price = finite_nonnegative(metadata.estimated_cost_per_1k)
        if price is None:
            continue
        table[model] = price
    return table


def _billing_report(
    models: Iterable[str], usages: Iterable["tuple[str, int, int, int, int]"]
) -> Dict[str, Any]:
    """复用 ``BillingEngine`` 的定价口径：未知模型 ``cost=None``，绝不记 0 元。

    ``models`` 是参与定价的模型集合；``usages`` 是 (model, tokens_in,
    tokens_out, tokens_cache_read, tokens_cache_write) 五元组（S3-5 四元
    记账后定价按未缓存/缓存读/缓存写分别计价）。返回 ``usage_report``
    结构（``models`` / ``total_cost`` / ``total_cost_complete`` /
    ``unknown_models`` / ``message``）。
    """
    from ..ai.economy import BillingEngine

    billing = BillingEngine(_price_table(models))
    # 定价+聚合+报表判定唯一权威是双引擎 TS 核心
    # （economy.billing ledger_report，dual104 A）：整表一次
    # IPC，浮点累加顺序与逐行 record_usage 重放一致，报表
    # 延迟不随账本行数线性增长（R2 口径不变）。
    return billing.ledger_report(list(usages))


def _usage_tuple(row: Any) -> "tuple[str, int, int, int, int]":
    """账本行 → 定价五元组；缓存列缺失（老行）按 0。"""
    keys = row.keys() if hasattr(row, "keys") else []
    tokens_in = stored_tokens(row["tokens_in"])
    cache_read, cache_write = cache_within_input(
        tokens_in,
        stored_tokens(row["tokens_cache_read"])
        if "tokens_cache_read" in keys else 0,
        stored_tokens(row["tokens_cache_write"])
        if "tokens_cache_write" in keys else 0)
    return (
        stored_usage_text(row["model"]) or "unknown",
        tokens_in,
        stored_tokens(row["tokens_out"]),
        cache_read,
        cache_write,
    )


def _cost_fields(report: Dict[str, Any]) -> Dict[str, Any]:
    """把 ``BillingEngine`` 报表映射成用量响应里统一的成本字段。"""
    return {
        "cost": report["total_cost"],
        "cost_complete": report["total_cost_complete"],
        "unknown_models": report["unknown_models"],
        "cost_message": report["message"],
        "budget_note": BUDGET_GUARD_NOTE,
        "by_model": [
            {"model": model, **detail}
            for model, detail in report["models"].items()
        ],
    }


def _space_clause(space_id: Optional[str],
                  visible_space_ids: Optional[Iterable[str]] = None,
                  ) -> "tuple[List[str], List[Any]]":
    """Space 过滤子句。

    给定 ``space_id``：精确匹配该 Space，global_legacy 不进
    （fail-closed 防串读，调用方已验 membership）。未给定且
    ``visible_space_ids`` 为 None（旧口径/内部根面）：已归属行
    恒可见，global_legacy 按认领窗口（登记 30 天内可见、逾期
    默认不可见，数据保留、认领清单仍可查）——
    ``src.common.global_legacy`` 单一规则。给定可见清单（十六
    批成员省略 space_id）：已归属行只认清单内 Space（被移出
    成员本人行不进计数），global_legacy 仍按认领窗口。
    """
    if space_id is not None:
        space, invalid = _space_filter(space_id)
        if invalid:
            return ["0"], []
        return ["space_id = ?"], [space]
    from ..common.global_legacy import legacy_sql_visible_clause

    if visible_space_ids is None:
        clause, params = legacy_sql_visible_clause(
            "space_id", "legacy_registered_at")
        return [clause], list(params)
    _clause, params = legacy_sql_visible_clause(
        "space_id", "legacy_registered_at")
    legacy = ("(space_id = '' AND (legacy_registered_at IS NULL"
              " OR legacy_registered_at = ''"
              " OR legacy_registered_at >= ?))")
    visible = []
    for item in usage_id_set_or_none(visible_space_ids) or []:
        space = usage_space_or_none(item)
        if space:
            visible.append(space)
    if not visible:
        return [legacy], list(params)
    placeholders = ",".join(["?"] * len(visible))
    return [f"(space_id IN ({placeholders}) OR {legacy})"], [
        *visible, *params]


def usage_summary(
    principal: str,
    *,
    include_callers: bool = False,
    owners: Optional[Iterable[str]] = None,
    space_id: Optional[str] = None,
    visible_space_ids: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """返回某账号可见的用量。

    ``include_callers=True`` 仅用于根账号：按 actor 与 key_owner 两个维度都
    返回；成员只看到**由本人发起的调用**，且响应里没有 ``by_actor``。

    成员视角刻意不按 ``key_owner`` 全量计数：主账号借用成员 Key 时，计费与
    额度仍记在 Key 主人名下（根视角能看到真实总量与代用记录），但成员侧
    的 ``calls`` / token 只统计 ``actor = 本人`` 的事件，避免"我的 Key 被谁
    用过"从计数里被察觉。

    ``owners`` 把账单限定在给定账号集合内（根=目标子树，成员=本人）；不传
    表示不做归属过滤（仅供进程内诊断，不暴露给 HTTP）。
    """
    pid = normalize_principal(principal)
    scope_owners = _scope_owners(owners)

    # R2 修复：汇总改走 SQL 侧 GROUP BY 聚合（整数求和精确、行数无关），
    # 不再把全表拉回 Python 逐行分桶。成员视角的 actor 过滤同样下推 SQL，
    # 与旧实现「fetch 后按 actor == pid 过滤」语义一致。
    clauses: List[str] = []
    params: List[Any] = []
    if scope_owners is not None:
        if not scope_owners:
            clauses.append("0")
        else:
            placeholders = ",".join(["?"] * len(scope_owners))
            clauses.append(f"key_owner IN ({placeholders})")
            params.extend(scope_owners)
    if not include_callers:
        # 成员侧只统计本人发起的调用；借用记录仍留在账本里供根账号核对。
        if not pid:
            clauses.append("0")
        else:
            clauses.append("actor = ?")
            params.append(pid)
    space_clauses, space_params = _space_clause(space_id, visible_space_ids)
    clauses.extend(space_clauses)
    params.extend(space_params)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    params_t = tuple(params)

    def _grouped(connection: sqlite3.Connection, field: str) -> List[Dict[str, Any]]:
        grouped_rows = connection.execute(
            f"SELECT {field} AS bucket_key, COUNT(*) AS calls, "
            + _token_sum("tokens_in") + " AS tokens_in, "
            + _token_sum("tokens_out") + " AS tokens_out, "
            + _token_sum("tokens_cache_read") + " AS tokens_cache_read, "
            + _token_sum("tokens_cache_write") + " AS tokens_cache_write "
            f"FROM account_usage_events{where} GROUP BY {field}",
            params_t,
        ).fetchall()
        merged: Dict[str, Dict[str, Any]] = {}
        for grouped in grouped_rows:
            # Stored blob/control bucket keys clean to one
            # bucket instead of repr buckets per corrupt row.
            key = stored_usage_text(grouped["bucket_key"])
            bucket = merged.setdefault(key, {
                field: key, "calls": 0, "tokens_in": 0,
                "tokens_out": 0, "tokens_cache_read": 0,
                "tokens_cache_write": 0, "total_tokens": 0})
            bucket["calls"] += stored_tokens(grouped["calls"])
            for col in ("tokens_in", "tokens_out",
                        "tokens_cache_read", "tokens_cache_write"):
                bucket[col] += stored_tokens(grouped[col])
            bucket["total_tokens"] = (
                bucket["tokens_in"] + bucket["tokens_out"])
        return sorted(merged.values(),
                      key=lambda item: item[field])

    with _lock, _connect() as connection:
        totals = connection.execute(
            "SELECT COUNT(*) AS calls, "
            + _token_sum("tokens_in") + " AS tokens_in, "
            + _token_sum("tokens_out") + " AS tokens_out, "
            + _token_sum("tokens_cache_read") + " AS tokens_cache_read, "
            + _token_sum("tokens_cache_write") + " AS tokens_cache_write "
            f"FROM account_usage_events{where}",
            params_t,
        ).fetchone()
        by_key_owner = _grouped(connection, "key_owner")
        by_space = _grouped(connection, "space_id")
        route_buckets = _grouped(connection, "route_grade")
        by_reasoning = _grouped(connection, "reasoning")
        by_actor = _grouped(connection, "actor") if include_callers else None
        # 计费按 (route_grade, model) 在 SQL 聚合：定价对四个 token
        # 腿线性，缓存腿逐行钳制后求和与逐行重放等价。逐行取回会
        # 让每行走 5 次 TS 判定 IPC（stored_tokens x4 + cache 钳制）
        # 且 ledger IPC 请求体随行数涨破 1MB 上限（3001 行实测）。
        cache_read_sum, cache_write_sum = _clamped_cache_sums()
        billing_rows = connection.execute(
            "SELECT route_grade, model, "
            + _token_sum("tokens_in") + " AS tokens_in, "
            + _token_sum("tokens_out") + " AS tokens_out, "
            + cache_read_sum + " AS tokens_cache_read, "
            + cache_write_sum + " AS tokens_cache_write "
            f"FROM account_usage_events{where} "
            "GROUP BY route_grade, model",
            params_t,
        ).fetchall()
    # Raw bucket keys that clean to the same label merge, as in
    # _grouped; sums are exact integers.
    billing: Dict["tuple[str, str]", List[int]] = {}
    for row in billing_rows:
        key = (stored_usage_text(row["route_grade"]),
               stored_usage_text(row["model"]) or "unknown")
        legs = billing.setdefault(key, [0, 0, 0, 0])
        for index, col in enumerate((
                "tokens_in", "tokens_out",
                "tokens_cache_read", "tokens_cache_write")):
            legs[index] += int(row[col] or 0)
    billing_tuples = [
        (grade, model, *legs)
        for (grade, model), legs in sorted(billing.items())]

    summary: Dict[str, Any] = {
        "principal": pid,
        "scope": "subtree" if include_callers else "self",
        "callers_visible": bool(include_callers),
        "calls": stored_tokens(totals["calls"]),
        "tokens_in": stored_tokens(totals["tokens_in"]),
        "tokens_out": stored_tokens(totals["tokens_out"]),
        "tokens_cache_read": stored_tokens(totals["tokens_cache_read"]),
        "tokens_cache_write": stored_tokens(totals["tokens_cache_write"]),
    }
    summary["total_tokens"] = summary["tokens_in"] + summary["tokens_out"]
    summary["space_id"] = _space_filter(space_id)[0]
    summary["by_key_owner"] = by_key_owner
    # 按 Space 拆账（'' = global_legacy 未认领）；给定 space_id 时
    # 只有该 Space 一档，旧口径含认领窗口内 legacy。
    summary["by_space"] = by_space
    # 第二季 V9：按路由分级拆账（light/hard/pinned/''=未分级旧行），每档带
    # 与总量同一口径的成本字段；未定价模型 cost=None 如实透传。
    by_route: List[Dict[str, Any]] = []
    for bucket in route_buckets:
        grade_rows = [r for r in billing_tuples
                      if r[0] == bucket["route_grade"]]
        bucket.update(
            _cost_fields(
                _billing_report(
                    (r[1] for r in grade_rows),
                    (r[1:] for r in grade_rows),
                )
            )
        )
        by_route.append(bucket)
    summary["by_route"] = by_route
    # 第三季 S3-3：按深度参数标签拆账（'' = 未带深度参数），能分辨哪些
    # 调用带了 effort/thinking 参数及其调用量/token 量。
    summary["by_reasoning"] = by_reasoning
    if include_callers:
        # 调用者身份只对根账号可见；成员响应里连这个键都不出现。
        summary["by_actor"] = by_actor
    # 成本：与预算护栏同一口径；未定价模型 ``cost=None`` 且明确提示，绝不按 0 元。
    # Total report aggregates the same tuples across grades by
    # model first, so one ledger call prices each model once.
    total_legs: Dict[str, List[int]] = {}
    for _grade, model, *legs in billing_tuples:
        merged = total_legs.setdefault(model, [0, 0, 0, 0])
        for index, leg in enumerate(legs):
            merged[index] += leg
    summary.update(
        _cost_fields(
            _billing_report(
                total_legs.keys(),
                ((model, *legs) for model, legs in total_legs.items()),
            )
        )
    )
    return summary


def _normalise_time(value: Optional[str]) -> Optional[str]:
    """把 ``since`` / ``until`` 归一成与账本相同的 ISO 形态（无时区按 UTC）。

    账本写的是 ``utc_now().isoformat()``；直接字符串比较时，缺时区的输入会
    少掉 ``+00:00`` 后缀而把边界行漏掉，所以先解析再统一输出。
    """
    if value is None or (isinstance(value, str)
                         and not value.strip()):
        return None
    if not isinstance(value, str):
        raise ValueError("usage time filter must be ISO text")
    from datetime import datetime, timezone

    parsed = datetime.fromisoformat(value.strip())
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()


def usage_events(
    principal: str,
    *,
    include_callers: bool = False,
    owners: Optional[Iterable[str]] = None,
    actor: Optional[str] = None,
    key_owner: Optional[str] = None,
    correlation_id: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    space_id: Optional[str] = None,
    visible_space_ids: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """按行返回用量明细（逐笔对账用），权限与 ``usage_summary`` 同一套规则。

    * 根账号：``owners`` 限定在目标子树，可按 ``actor`` / ``key_owner`` 过滤；
    * 成员：**强制** ``actor = 本人``（即使传了别人的 actor 也查不到），
      与用量页"只算自己"的口径一致；
    * 支持 ``correlation_id``、``since`` / ``until``、分页（``limit``/``offset``）。

    每笔都带成本（未定价模型 ``cost=None`` + ``pricing_status="unknown"``），
    因此"这笔钱是谁花的"可以直接在接口里回答，不用再去翻 SQLite。
    """
    pid = normalize_principal(principal)
    scope_owners = _scope_owners(owners)

    from ..common.limit_value import clamped_limit

    limit_value = clamped_limit(limit, default=50, low=1, high=200)
    offset_value = clamped_limit(
        offset, default=0, low=0, high=1_000_000_000)

    since_value = _normalise_time(since)
    until_value = _normalise_time(until)
    if since_value and until_value and since_value > until_value:
        raise ValueError("usage time window is reversed")

    clauses: List[str] = []
    params: List[Any] = []
    if scope_owners is None:
        pass
    elif not scope_owners:
        clauses.append("0")
    else:
        placeholders = ",".join(["?"] * len(scope_owners))
        clauses.append(f"key_owner IN ({placeholders})")
        params.extend(scope_owners)
    actor_filter = normalize_principal(actor) if actor else None
    owner_filter = (normalize_principal(key_owner)
                    if key_owner else None)
    correlation_filter = (
        usage_label_or_none(correlation_id, MAX_USAGE_ID_CHARS)
        if correlation_id else None)
    if not include_callers:
        if not pid:
            clauses.append("0")
        else:
            clauses.append("actor = ?")
            params.append(pid)
    else:
        if actor:
            if actor_filter:
                clauses.append("actor = ?")
                params.append(actor_filter)
            else:
                clauses.append("0")
        if key_owner:
            if owner_filter:
                clauses.append("key_owner = ?")
                params.append(owner_filter)
            else:
                clauses.append("0")
    if correlation_id:
        if correlation_filter:
            clauses.append("correlation_id = ?")
            params.append(correlation_filter)
        else:
            clauses.append("0")
    if since_value:
        clauses.append("created_at >= ?")
        params.append(since_value)
    if until_value:
        clauses.append("created_at <= ?")
        params.append(until_value)
    space_clauses, space_params = _space_clause(space_id, visible_space_ids)
    clauses.extend(space_clauses)
    params.extend(space_params)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""

    with _lock, _connect() as connection:
        total = int(
            connection.execute(
                f"SELECT COUNT(*) FROM account_usage_events{where}", tuple(params)
            ).fetchone()[0]
        )
        aggregate_rows = connection.execute(
            "SELECT model, " + _token_sum("tokens_in")
            + " AS tokens_in, " + _token_sum("tokens_out")
            + " AS tokens_out, " + _token_sum("tokens_cache_read")
            + " AS tokens_cache_read, "
            + _token_sum("tokens_cache_write")
            + " AS tokens_cache_write "
            f"FROM account_usage_events{where} GROUP BY model",
            tuple(params),
        ).fetchall()
        rows = connection.execute(
            "SELECT * FROM account_usage_events"
            f"{where} ORDER BY id DESC LIMIT ? OFFSET ?",
            tuple(params) + (limit_value, offset_value),
        ).fetchall()

    report = _billing_report(
        (stored_usage_text(row["model"]) for row in aggregate_rows),
        (_usage_tuple(row) for row in aggregate_rows),
    )

    # 逐笔成本：与上方的合计使用同一价格表，避免"合计有价、明细没价"。
    from ..ai.economy import BillingEngine

    page_billing = BillingEngine(
        _price_table(stored_usage_text(row["model"]) for row in rows)
    )
    page_costs = page_billing.estimate_costs(
        [_usage_tuple(row) for row in rows])
    events: List[Dict[str, Any]] = []
    for row, cost in zip(rows, page_costs):
        model = stored_usage_text(row["model"])
        tokens_in = stored_tokens(row["tokens_in"])
        tokens_out = stored_tokens(row["tokens_out"])
        cache_read, cache_write = cache_within_input(
            tokens_in,
            stored_tokens(row["tokens_cache_read"])
            if "tokens_cache_read" in row.keys() else 0,
            stored_tokens(row["tokens_cache_write"])
            if "tokens_cache_write" in row.keys() else 0)
        events.append(
            {
                "id": stored_tokens(row["id"]),
                "created_at": stored_usage_text(row["created_at"]),
                "actor": stored_usage_text(row["actor"]),
                "key_owner": stored_usage_text(row["key_owner"]),
                "model": model,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "tokens_cache_read": cache_read,
                "tokens_cache_write": cache_write,
                "total_tokens": tokens_in + tokens_out,
                "estimated": stored_estimated(row["estimated"]),
                "session_id": stored_usage_text(row["session_id"]),
                "correlation_id": stored_usage_text(
                    row["correlation_id"]),
                "route_grade": stored_usage_text(row["route_grade"]) if "route_grade" in row.keys() else "",
                "reasoning": stored_usage_text(row["reasoning"]) if "reasoning" in row.keys() else "",
                "key_id": stored_usage_text(row["key_id"]) if "key_id" in row.keys() else "",
                "space_id": stored_usage_text(row["space_id"]) if "space_id" in row.keys() else "",
                "global_legacy": not (
                    stored_usage_text(row["space_id"]) if "space_id" in row.keys() else ""),
                "cost": None if cost is None else round(float(cost), 6),
                "pricing_status": "unknown" if cost is None else "priced",
                "message": BillingEngine.UNKNOWN_COST_MESSAGE if cost is None else "",
            }
        )

    result: Dict[str, Any] = {
        "principal": pid,
        "scope": "subtree" if include_callers else "self",
        "callers_visible": bool(include_callers),
        "filters": {
            "actor": actor_filter,
            "key_owner": owner_filter,
            "correlation_id": correlation_filter,
            "since": since_value,
            "until": until_value,
            "space_id": _space_filter(space_id)[0],
        },
        "total": total,
        "limit": limit_value,
        "offset": offset_value,
        "count": len(events),
        "has_more": offset_value + len(events) < total,
        "events": events,
    }
    result.update(_cost_fields(report))
    return result


def key_usage_summary(key_id: str, *, days: Optional[int] = None) -> Dict[str, Any]:
    """按 Key（模型配置 id）归集用量：调用数 / token / 花费 / 最后使用时间。

    这是 Key 级限额（S3-3 A1）的数据面：``days`` 给定时只统计最近 N 天
    （限额周期窗口与 30 天花费都走这里）。成本口径与 ``usage_summary``
    完全一致——未定价模型 ``cost=None``、``pricing_status="unknown"``，
    绝不按 0 元汇报。账本里没有这把 Key 的行时返回零调用 + cost=None
    （没有任何用量记录不等于"已确认免费"）。限额核算不套
    global_legacy 逾期不可见（展示口径才套），防漏算漏拦。
    """
    kid = usage_label_or_none(key_id, MAX_USAGE_ID_CHARS) or ""
    days_value = None
    if days is not None:
        days_value = usage_days_or_none(days)
        if days_value is None:
            raise ValueError("usage days window is invalid")
    result: Dict[str, Any] = {
        "key_id": kid,
        "days": days,
        "calls": 0,
        "tokens_in": 0,
        "tokens_out": 0,
        "tokens_cache_read": 0,
        "tokens_cache_write": 0,
        "total_tokens": 0,
        "last_used_at": None,
        "cost": None,
        "pricing_status": "unknown",
    }
    if not kid:
        return result
    clauses = ["key_id = ?"]
    params: List[Any] = [kid]
    if days is not None:
        from datetime import timedelta

        from src._time import utc_now

        cutoff = (utc_now() - timedelta(days=days_value)).isoformat()
        clauses.append("created_at >= ?")
        params.append(cutoff)
    where = " WHERE " + " AND ".join(clauses)
    with _lock, _connect() as connection:
        rows = connection.execute(
            "SELECT model, tokens_in, tokens_out, tokens_cache_read, "
            "tokens_cache_write, created_at "
            f"FROM account_usage_events{where}",
            tuple(params),
        ).fetchall()
    if not rows:
        return result
    result["calls"] = len(rows)
    result["tokens_in"] = sum(stored_tokens(row["tokens_in"]) for row in rows)
    result["tokens_out"] = sum(stored_tokens(row["tokens_out"]) for row in rows)
    result["tokens_cache_read"] = sum(stored_tokens(row["tokens_cache_read"]) for row in rows)
    result["tokens_cache_write"] = sum(stored_tokens(row["tokens_cache_write"]) for row in rows)
    result["total_tokens"] = result["tokens_in"] + result["tokens_out"]
    result["last_used_at"] = max(
        (stored_usage_text(row["created_at"]) for row in rows),
        default=None) or None
    report = _billing_report(
        (stored_usage_text(row["model"]) for row in rows),
        (_usage_tuple(row) for row in rows),
    )
    # 合计不完整（有未定价模型参与）时 cost 必须是 None：部分合计冒充总花费
    # 会让限额判定误以为"还没花到上限"。已知部分单独放在 cost_known_part。
    result["cost"] = report["total_cost"] if report["total_cost_complete"] else None
    result["cost_known_part"] = report["total_cost"]
    result["pricing_status"] = (
        "priced" if report["total_cost_complete"] else "unknown"
    )
    result["unknown_models"] = report["unknown_models"]
    return result


# Core-fusion batch2 B: 用量 Space 归属迁移 / 认领 / 回滚


def _usage_totals(connection: sqlite3.Connection) -> Dict[str, int]:
    columns = {
        str(row[1]) for row in connection.execute(
            "PRAGMA table_info(account_usage_events)").fetchall()
    }
    cache_read = _token_sum("tokens_cache_read") \
        if "tokens_cache_read" in columns else "0"
    cache_write = _token_sum("tokens_cache_write") \
        if "tokens_cache_write" in columns else "0"
    row = connection.execute(
        "SELECT COUNT(*), " + _token_sum("tokens_in") + ", "
        + _token_sum("tokens_out") + ","
        f" {cache_read}, {cache_write} FROM account_usage_events"
    ).fetchone()
    return {
        "calls": stored_tokens(row[0]),
        "tokens_in": stored_tokens(row[1]),
        "tokens_out": stored_tokens(row[2]),
        "tokens_cache_read": stored_tokens(row[3]),
        "tokens_cache_write": stored_tokens(row[4]),
    }


def _bot_id_of_row(actor: str, session_id: str) -> str:
    session = stored_usage_text(session_id)
    if session.startswith("workbench-") and len(session) > len("workbench-"):
        return session[len("workbench-"):]
    return stored_usage_text(actor)


def _default_space_resolver(bot_id: str) -> str:
    """bot_id -> 当前 Space id；查不到/无 Space 返回 ''（legacy）。"""
    if not bot_id:
        return ""
    try:
        from ..workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot_unscoped(str(bot_id))
    except Exception:  # noqa: BLE001 - 解析失败按 legacy，不编造归属
        logger.warning("usage space resolver failed for %s", bot_id,
                       exc_info=True)
        return ""
    if not bot:
        return ""
    return usage_space_or_none(bot.get("space_id")) or ""


def migrate_usage_to_space(resolver=None, *, backup: bool = True) -> Dict[str, Any]:
    """存量无 Space 用量迁 Space：备份（补列前）/归属/对账/幂等。

    归属：session workbench-<bot_id> 或 actor=bot_id 经 resolver
    唯一解析；解析不到留 global_legacy 并登记认领窗口（已登记
    不刷新）。已归属行不动，只改归属列绝不删行；对账不守恒
    抛错，调用方用备份回滚。备份含用量明细与原库同级敏感，
    路径只回进程内调用方。
    """
    from src._time import utc_now

    resolve = resolver or _default_space_resolver
    path = db_path()
    backup_path: Optional[str] = None
    before: Dict[str, int] = {
        "calls": 0, "tokens_in": 0, "tokens_out": 0,
        "tokens_cache_read": 0, "tokens_cache_write": 0}
    with _lock:
        if os.path.exists(path):
            with connect_sqlite_readonly(path) as raw:
                if raw.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' "
                        "AND name='account_usage_events'").fetchone():
                    before = _usage_totals(raw)
                if backup:
                    stamp = utc_now().strftime("%Y%m%dT%H%M%S%f")
                    backup_path = f"{path}.bak-space-migration-{stamp}"
                    with connect_sqlite_backup_target(backup_path) as dest:
                        raw.backup(dest)
        connection = _connect()
        try:
            rows = connection.execute(
                "SELECT id, actor, session_id FROM account_usage_events "
                "WHERE space_id = ''").fetchall()
            bot_space: Dict[str, str] = {}
            attributed = 0
            for row in rows:
                bot_id = _bot_id_of_row(row["actor"], row["session_id"])
                if bot_id not in bot_space:
                    try:
                        resolved = usage_space_or_none(resolve(bot_id))
                    except Exception:  # noqa: BLE001
                        logger.warning("usage space resolver raised for %s",
                                       bot_id, exc_info=True)
                        resolved = None
                    # Garbage resolver output stays legacy, never
                    # a repr Space attribution.
                    bot_space[bot_id] = resolved or ""
                if bot_space[bot_id]:
                    connection.execute(
                        "UPDATE account_usage_events SET space_id = ?, "
                        "legacy_registered_at = NULL WHERE id = ?",
                        (bot_space[bot_id], int(row["id"])))
                    attributed += 1
            connection.execute(
                "UPDATE account_usage_events SET legacy_registered_at = ? "
                "WHERE space_id = '' AND (legacy_registered_at IS NULL "
                "OR legacy_registered_at = '')",
                (utc_now().isoformat(),))
            legacy = int(connection.execute(
                "SELECT COUNT(*) FROM account_usage_events "
                "WHERE space_id = ''").fetchone()[0])
            after = _usage_totals(connection)
            connection.commit()
        finally:
            connection.close()
    if before != after:
        raise RuntimeError(
            f"usage space migration reconcile failed: {before} != {after}; "
            f"restore backup {backup_path}")
    return {"backup_path": backup_path, "before": before, "after": after,
            "attributed": attributed, "legacy": legacy}


def rollback_usage_space_migration(backup_path: str) -> Dict[str, Any]:
    """回滚：整文件恢复迁移备份（备份保留不删，清初始化缓存）。"""
    path = os.path.abspath(db_path())
    backup = os.path.abspath(str(backup_path or ""))
    if not backup or not os.path.exists(backup):
        raise FileNotFoundError(f"usage migration backup not found: {backup}")
    if os.path.dirname(backup) != os.path.dirname(path):
        raise ValueError("usage migration backup must sit beside the ledger")
    with _lock:
        with connect_sqlite_readonly(backup) as source:
            totals = _usage_totals(source)
            with connect_sqlite_backup_target(path) as dest:
                source.backup(dest)
        _initialised.pop(path, None)
        _initialised.pop(db_path(), None)
    return {"restored_from": backup, "totals": totals}


def list_legacy_usage(limit: int = 200) -> Dict[str, Any]:
    """global_legacy 认领清单（含逾期默认不可见行，绝不删）。"""
    from ..common.global_legacy import legacy_deadline, legacy_visible

    from ..common.limit_value import clamped_limit

    limit_value = clamped_limit(limit, default=200, low=1, high=1000)
    with _lock, _connect() as connection:
        total = int(connection.execute(
            "SELECT COUNT(*) FROM account_usage_events WHERE space_id = ''"
        ).fetchone()[0])
        rows = connection.execute(
            "SELECT id, created_at, actor, key_owner, model, tokens_in, "
            "tokens_out, session_id, correlation_id, legacy_registered_at "
            "FROM account_usage_events WHERE space_id = '' "
            "ORDER BY id DESC LIMIT ?", (limit_value,)).fetchall()
    items = []
    for row in rows:
        registered = row["legacy_registered_at"]
        deadline = legacy_deadline(registered)
        items.append({
            "id": stored_tokens(row["id"]),
            "created_at": stored_usage_text(row["created_at"]),
            "actor": stored_usage_text(row["actor"]),
            "key_owner": stored_usage_text(row["key_owner"]),
            "model": stored_usage_text(row["model"]),
            "tokens_in": stored_tokens(row["tokens_in"]),
            "tokens_out": stored_tokens(row["tokens_out"]),
            "session_id": stored_usage_text(row["session_id"]),
            "correlation_id": stored_usage_text(
                row["correlation_id"]),
            "global_legacy": True,
            "legacy_registered_at": registered,
            "claim_deadline": deadline.isoformat() if deadline else None,
            "visible_by_default": legacy_visible("", registered),
        })
    return {"count": total, "items": items,
            "note": "登记满 30 天未认领默认不可见；数据保留，认领后恢复，绝不自动删除。"}


def claim_legacy_usage(space_id: str, *, actor: Optional[str] = None,
                       session_id: Optional[str] = None) -> Dict[str, Any]:
    """认领 legacy 用量到 Space（只改归属；须给选择器防整表误认领）。"""
    space = usage_space_or_none(space_id)
    if not space:
        raise ValueError("claim target space_id must be a real Space id")
    clauses = ["space_id = ''"]
    params: List[Any] = []
    if actor:
        actor_id = normalize_principal(actor)
        if not actor_id:
            raise ValueError("claim actor selector is invalid")
        clauses.append("actor = ?")
        params.append(actor_id)
    if session_id:
        session = usage_label_or_none(session_id, MAX_USAGE_ID_CHARS)
        if not session:
            raise ValueError("claim session selector is invalid")
        clauses.append("session_id = ?")
        params.append(session)
    if len(clauses) == 1:
        raise ValueError("claim requires an actor or session_id selector")
    with _lock, _connect() as connection:
        cursor = connection.execute(
            "UPDATE account_usage_events SET space_id = ?, "
            "legacy_registered_at = NULL WHERE " + " AND ".join(clauses),
            [space, *params])
        claimed = int(cursor.rowcount or 0)
        connection.commit()
    return {"space_id": space, "claimed": claimed}
