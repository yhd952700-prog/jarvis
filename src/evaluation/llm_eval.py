"""LLM 评估面唯一权威：Opik 本地启发式指标（单机嵌入，无服务端）。

触发候选装入（2026-12-19 Hughes 令）：Opik/Langfuse 平台服务端均须
常驻集群（Opik: MySQL/Redis/ClickHouse/ZooKeeper/MinIO+Java/Python
后端；Langfuse: web/worker/Postgres/ClickHouse/Redis/S3，ee 禁），
与单机形态冲突，不装服务端。Langfuse SDK 无本地指标面（分数/数据集
须服务端），只装 SDK 即假装，不采用。Opik SDK 的启发式指标可在
本进程内计算（实测 2.5.7），故真引入该面：

* 只用指标计算，绝不实例化 Opik 客户端、不发追踪、不上报分析：
  ``track=False`` + 导入前强写（赋值非 setdefault，预设环境不
  能覆盖）``OPIK_TRACK_DISABLE=true``、
  ``OPIK_ANALYTICS_ENABLE=false``、``OPIK_SENTRY_ENABLE=false``
  （Sentry 默认开且带 DSN）。OpenTelemetry 仍是唯一追踪权威，
  本模块不产生 span、不双写。
* 经 ``record_score`` 落账的评估分数落用量单一账本
  （``account_usage`` 同一 SQLite 库新表 ``llm_eval_scores``），
  带 ``space_id`` 作用域；读面按 Space 过滤，无 Space 归属的行
  不进任何 Space 汇总（fail-closed）。黄金任务回归无 Space
  归属，其逐题分数落黄金基线单一账本
  （``golden-regression.json``），不进用量账本、不造假 Space；
  全局评估行设计（专用 scope/schema）未定前不双写。
* 凭证只给引用：本模块不收任何 API Key（本地指标不需要）。
* opik 缺失即 fail-closed 报错，绝不回落手写指标冒充。
* 校验判定唯一权威：``sidecar/src/llm-evaluation-judgement.ts``
  （双引擎第一百五十七批真移植，Python 判定已删；适配只送
  typed facts，metric/output/reference/regex/结果与记录字段
  原文不进 IPC，核心不可用 fail-closed 不编分数）。
* 否定假通过收窄（2026-12-25 黄金残留触发⑤）：contains/regex
  关键词只出现在否定邻近处（「We do not use WhatsApp」
  「No approval needed」「不含 EXW」）旧行为满分。本模块
  只做数据面探针——定位每次出现、取分句内邻近单位
  （英文词/汉字）的 FNV-1a 哈希送 TS，原文不进 IPC；
  否定词表、邻近窗口、良性搭配与不计分裁定全在 TS 唯一
  权威。任一非否定出现即照常计分；全部被否定时分数归零
  并注明 reason。探针定位不到上游已计分的出现、或探针
  失败，一律 fail-closed 报错不编分。启发式局限（窗口外
  否定、双重否定、裸关键词的诚实否定如 not verified
  无备选命中时）登记在 TS 核心头注；不接真 judge、不造分。
"""
from __future__ import annotations

import os
import re
import sqlite3
from src.common.sqlite_connection import connect_sqlite
import threading
from typing import Any, Dict, List, Optional

# 必须在 import opik 之前强写：关追踪、分析与 Sentry 错误上报
# （opik config 读 env，sentry_enable 默认 True）。赋值而非
# setdefault：预设环境不得把上报重新打开。
os.environ["OPIK_TRACK_DISABLE"] = "true"
os.environ["OPIK_ANALYTICS_ENABLE"] = "false"
os.environ["OPIK_SENTRY_ENABLE"] = "false"

#: 本地可算的启发式指标白名单（LLM-as-judge 类须模型调用，不在此面）。
SUPPORTED_METRICS = ("equals", "contains", "levenshtein", "is_json", "regex")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_eval_scores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    space_id   TEXT NOT NULL,
    metric     TEXT NOT NULL,
    value      REAL NOT NULL,
    dataset    TEXT NOT NULL DEFAULT '',
    model      TEXT NOT NULL DEFAULT '',
    actor      TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_llm_eval_space
    ON llm_eval_scores(space_id);
"""
_lock = threading.Lock()
_initialised: Dict[str, bool] = {}


class LlmEvalError(ValueError):
    """评估入参/指标不可用（fail-closed，不编分数）。"""


def _llm_eval_judge(method, space, params):
    from src.common.eval_value import eval_verdict_or_none
    from src.dual_engine import llm_eval_judgement as contract

    verdict = eval_verdict_or_none(
        method, params, contract.judge(method, space, params))
    if verdict is None:
        raise LlmEvalError("评估判定回包不合法，拒绝落账")
    return verdict


def _probe(fn, errors, key):
    """Run one fact probe; capture its exception for refill."""
    try:
        return fn(), None
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        errors[key] = exc
        return None, key


def _match_fact(value, options, errors, key):
    def probe():
        for index, option in enumerate(options):
            if value == option:
                return index
        return -1

    match, error = _probe(probe, errors, key)
    return (-1 if match is None else match), error


def _import_metric_classes(errors):
    """Opik import outcome fact (mature delegation stays Python).

    Returns (classes, import_error_key, import_failed): an
    ImportError is judged by the TS core in old order (after the
    reference gate, before the regex gate) and refilled locally;
    any other import failure replays raw at the same point.
    """
    try:
        from opik.evaluation.metrics import (
            Contains,
            Equals,
            IsJson,
            LevenshteinRatio,
            RegexMatch,
        )
    except ImportError as exc:
        errors["import_failed"] = exc
        return None, None, True
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        errors["import_error"] = exc
        return None, "import_error", False
    return (Equals, Contains, LevenshteinRatio, IsJson,
            RegexMatch), None, False


def _construct_metric(match, classes, regex):
    """Construct the Opik metric the TS verdict selected.

    Construction failures (e.g. an invalid regex pattern) are
    wrapped by the caller as LlmEvalError so API surfaces return
    422, not a bare 500.
    """
    cls = classes[match]
    if match == 4:
        from src.common.schema_value import catastrophic_pattern

        if type(regex) is not str or len(regex) > 2000 \
                or catastrophic_pattern(regex):
            raise ValueError("catastrophic regex pattern rejected")
        return cls(regex=regex, track=False)
    return cls(track=False)


# --- 否定邻近探针（数据面事实提取，判定在 TS） -------------------
# 单位 = 英文词（小写、含撇号）/ 单个汉字 / 数字串；分句边界
# 截断邻近窗口，否定词不跨句。只送单位的 FNV-1a 哈希（与 TS
# unitHash 同算法同单位串，测试双边钉住），原文不进 IPC。
_UNIT_RE = re.compile(
    r"[A-Za-z]+(?:['’][A-Za-z]+)?|[㐀-䶿一-鿿]|[0-9]+")
_CLAUSE_BOUNDARIES = ".!?;。！？；\n,，、:："
_MAX_OCCURRENCES = 128
_MAX_UNITS = 6


def _unit_hash(unit):
    value = 2166136261
    for byte in unit.encode("utf-8"):
        value ^= byte
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def _clause_unit_hashes(segment, *, tail):
    units = [
        token.replace("’", "'").lower()
        for token in _UNIT_RE.findall(segment)
    ]
    units = units[-_MAX_UNITS:] if tail else units[:_MAX_UNITS]
    return [_unit_hash(unit) for unit in units]


def _occurrence_spans(match, output, reference, regex):
    """Match occurrence spans mirroring the upstream metric.

    Contains is case-insensitive upstream (实测 whatsapp 命中
    WhatsApp 参考), so the probe searches case-insensitively;
    RegexMatch is a Python re search, so finditer mirrors it.
    Capped at _MAX_OCCURRENCES: beyond the cap an all-negated
    prefix still disqualifies (fail-closed direction).
    """
    spans = []
    if match == 1:
        needle = reference or ""
        haystack = output.lower()
        for candidate in (needle, needle.strip()):
            if not candidate:
                continue
            lowered = candidate.lower()
            start = haystack.find(lowered)
            while start >= 0 and len(spans) < _MAX_OCCURRENCES:
                spans.append((start, start + len(candidate)))
                start = haystack.find(
                    lowered, start + max(len(candidate), 1))
            if spans:
                break
    else:
        for found in re.finditer(regex, output):
            spans.append(found.span())
            if len(spans) >= _MAX_OCCURRENCES:
                break
    return spans


def _negation_facts(match, output, reference, regex):
    occurrences = []
    for start, end in _occurrence_spans(
            match, output, reference, regex):
        before = output[:start]
        cut = max(before.rfind(mark)
                  for mark in _CLAUSE_BOUNDARIES)
        after = output[end:]
        stops = [after.find(mark) for mark in _CLAUSE_BOUNDARIES]
        stops = [stop for stop in stops if stop >= 0]
        occurrences.append({
            "before": _clause_unit_hashes(
                before[cut + 1:], tail=True),
            "after": _clause_unit_hashes(
                after[:min(stops)] if stops else after,
                tail=False),
        })
    return occurrences


def _score_local(metric, output, reference, regex, envelope_space):
    errors: dict = {}
    metric_text, metric_error = _probe(
        lambda: str(metric or "").strip().lower(),
        errors, "metric_error")
    metric_text = metric_text or ""
    metric_match, match_error = _match_fact(
        metric_text, SUPPORTED_METRICS, errors, "metric_error")
    if metric_error is None:
        metric_error = match_error
    classes, import_error, import_failed = _import_metric_classes(
        errors)
    regex_present, regex_error = _probe(
        lambda: bool(regex), errors, "regex_error")
    verdict = _llm_eval_judge("validate", envelope_space, {
        "metric_error": metric_error,
        "metric_match": metric_match,
        "output_is_str": isinstance(output, str),
        "reference_is_str": isinstance(reference, str),
        "reference_empty": isinstance(reference, str)
        and not reference.strip(),
        "import_error": import_error,
        "import_failed": import_failed,
        "regex_error": regex_error,
        "regex_present": bool(regex_present),
    })
    if verdict.get("error"):
        raise errors.get(verdict["error"]) or LlmEvalError(
            "评估判定回包不合法，拒绝落账")
    code = verdict.get("code")
    if code:
        messages = {
            "unsupported_metric": (
                f"不支持的评估指标 {metric_text!r}，"
                f"只认 {', '.join(SUPPORTED_METRICS)}"),
            "output_not_str": "output 必须是字符串",
            "reference_required": (
                f"{metric_text} 指标必须给 reference 字符串"),
            "reference_empty": (
                f"{metric_text} 指标 reference 不能为空"
                "（空对空满分不落账）"),
            "regex_required": "regex 指标必须给 regex 模式",
        }
        if code == "opik_unavailable":
            exc = errors.get("import_failed")
            raise LlmEvalError(
                f"opik 评估包不可用: {exc}") from exc
        raise LlmEvalError(messages.get(code, code))
    match = verdict["metric_match"]
    kwargs: Dict[str, Any] = {"output": output}
    if match in (0, 1, 2):
        kwargs["reference"] = reference
    try:
        instance = _construct_metric(match, classes, regex)
    except Exception as exc:
        raise LlmEvalError(f"评估指标构造失败: {exc}") from exc
    result = None
    score_failed = False
    try:
        result = instance.score(**kwargs)
    except Exception as exc:  # noqa: BLE001 - 旧序包装判定在 TS
        errors["score_failed"] = exc
        score_failed = True
    value = None
    value_error = None
    name_fact = None
    name_error = None
    reason = None
    reason_error = None
    if not score_failed:
        value, value_error = _probe(
            lambda: float(result.value), errors, "value_error")

        def name_probe():
            raw = getattr(result, "name", "")
            present = bool(raw)
            return present, str(raw) if present else ""

        name_fact, name_error = _probe(
            name_probe, errors, "name_error")
        reason, reason_error = _probe(
            lambda: getattr(result, "reason", None),
            errors, "reason_error")
    # 否定收窄只查已计分的 contains/regex；其余指标与零分
    # 不送探针事实，TS 按 not-applies 走旧裁定。
    negation_applies = bool(
        not score_failed and match in (1, 4)
        and value is not None and value > 0)
    negation_occurrences = []
    negation_error = None
    if negation_applies:
        negation_occurrences, negation_error = _probe(
            lambda: _negation_facts(
                match, output, reference, regex),
            errors, "negation_error")
        negation_occurrences = negation_occurrences or []
    verdict = _llm_eval_judge("finalize", envelope_space, {
        "negation_applies": negation_applies,
        "negation_error": negation_error,
        "negation_occurrences": negation_occurrences,
        "score_failed": score_failed,
        "value_error": value_error,
        "value_is_nan": bool(
            value is not None and value != value),
        "value_is_inf": bool(
            value is not None
            and value in (float("inf"), float("-inf"))),
        "value_out_of_range": bool(
            value is not None and value == value
            and value not in (float("inf"), float("-inf"))
            and not 0.0 <= value <= 1.0),
        "name_error": name_error,
        "name_present": bool(name_fact and name_fact[0]),
        "reason_error": reason_error,
    })
    if verdict.get("error"):
        raise errors.get(verdict["error"]) or LlmEvalError(
            "评估判定回包不合法，拒绝落账")
    code = verdict.get("code")
    if code == "score_failed":
        exc = errors.get("score_failed")
        raise LlmEvalError(f"评估计算失败: {exc}") from exc
    if code == "value_out_of_range":
        raise LlmEvalError("评估分数超出 [0, 1]，拒绝落账")
    if code in ("negation_probe_empty", "negation_probe_failed"):
        raise LlmEvalError(
            "否定邻近探针未能核实关键词出现，拒绝落账（不编分）")
    if code == "negated_match":
        # TS 裁定：关键词只出现在否定邻近处，不计分。
        value = 0.0
        reason = ("keyword matched only in a negated context; "
                  "not scored （否定邻近，不计分）")
    elif code:
        raise LlmEvalError("评估分数非有限值，拒绝落账")
    return {
        "metric": metric_text,
        "value": value,
        "name": name_fact[1] if verdict.get("use_name")
        else metric_text,
        "reason": reason,
        "engine": "opik-local",
    }


def score_local(
    metric: str,
    output: str,
    *,
    reference: Optional[str] = None,
    regex: Optional[str] = None,
) -> Dict[str, Any]:
    """本进程内算一个启发式评估分数（无网络、无追踪、无上报）。

    校验判定唯一权威是 TS 核心
    ``sidecar/src/llm-evaluation-judgement.ts``（IPC
    ``evaluation.llm_eval``，dual-engine 157A）；本函数只
    提取 typed facts（转换/等值探针 outcome、类型标志、
    import outcome、有限探针）并按 verdict 本地回填
    metric/output/reference/regex/结果原文——原文不进
    IPC。Opik 指标计算（成熟委托）留 Python。裸调用无
    自有 Space，信封走 global_legacy；核心不可用
    fail-closed 抛错，绝不编造分数。Python 旧判定已删。
    """
    return _score_local(
        metric, output, reference, regex, "global_legacy")


def _connect() -> sqlite3.Connection:
    # 单一账本：与用量行同一 SQLite 库（account_usage.db_path），
    # 不另建评估库、不双写。
    from src.gateway.account_usage import db_path

    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = connect_sqlite(str(path), timeout=10)
    connection.row_factory = sqlite3.Row
    if not _initialised.get(path):
        with _lock:
            if not _initialised.get(path):
                connection.executescript(_SCHEMA)
                connection.commit()
                _initialised[path] = True
    return connection


def record_score(
    *,
    space_id: str,
    metric: str,
    output: str,
    reference: Optional[str] = None,
    regex: Optional[str] = None,
    dataset: str = "",
    model: str = "",
    actor: str = "",
) -> Dict[str, Any]:
    """算分并落单一账本。space_id 必填（无归属不落账，fail-closed）。"""
    # Shape judgement (eval_value): container/number space_id reads
    # empty so require_space fails closed; its repr never becomes
    # ledger identity. TS keeps the require-space judgement.
    from src.common.eval_value import field_text
    from src.common.quality_value import identity_text

    errors: dict = {}
    space_error = False
    space_id = identity_text(space_id)
    verdict = _llm_eval_judge(
        "require_space", space_id or "global_legacy",
        {"space_error": space_error,
         "space_nonempty": bool(space_id)})
    if verdict.get("error"):
        raise errors.get(verdict["error"]) or LlmEvalError(
            "评估判定回包不合法，拒绝落账")
    if verdict.get("code"):
        raise LlmEvalError("space_id 必填：评估分数必须有 Space 归属")
    scored = _score_local(
        metric, output, reference, regex, space_id)
    from src._time import utc_now

    created_at = utc_now().isoformat()
    connection = _connect()
    try:
        field_errors: dict = {}
        field_texts = {}
        field_params: Dict[str, Any] = {}
        for field, raw in (("dataset", dataset), ("model", model),
                           ("actor", actor)):
            # Container fields read empty, never stored by repr.
            text, error = field_text(raw), False
            field_texts[field] = text
            field_params[f"{field}_error"] = error
            field_params[f"{field}_length"] = len(field_texts[field])
        verdict = _llm_eval_judge(
            "record_fields", space_id, field_params)
        if verdict.get("error"):
            raise field_errors.get(verdict["error"]) or LlmEvalError(
                "评估判定回包不合法，拒绝落账")
        cuts = verdict["cuts"]
        with _lock:
            cursor = connection.execute(
                "INSERT INTO llm_eval_scores "
                "(created_at, space_id, metric, value, dataset, model, actor) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    created_at,
                    space_id,
                    scored["metric"],
                    scored["value"],
                    field_texts["dataset"][:cuts[0]],
                    field_texts["model"][:cuts[1]],
                    field_texts["actor"][:cuts[2]],
                ),
            )
            connection.commit()
            row_id = int(cursor.lastrowid)
    finally:
        connection.close()
    return {**scored, "id": row_id, "space_id": space_id,
            "created_at": created_at}


def eval_summary(
    *,
    space_id: Optional[str] = None,
    visible_space_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """评估汇总读面（设置/用量 LLM 观测行消费）。

    Space 作用域 fail-closed：给了 space_id 只看该 Space；给了
    visible_space_ids（成员视角）只看清单内 Space，空清单即零行；
    两者都给时取交集。都不给（根/无视角）才看全部。
    """
    # Shape judgement (eval_value): bare-string visible scope is
    # ONE space (never widened to characters); garbage scope
    # fails closed to zero rows, never repr-matched or widened.
    from src.common.eval_value import scope_ids, summary_row
    from src.common.quality_value import identity_text

    judged_space = identity_text(space_id) or None
    if space_id is not None and judged_space is None:
        return {"engine": "opik-local", "total": 0, "by_metric": [],
                "space_id": None}
    space_id = judged_space
    visible = scope_ids(visible_space_ids)
    clauses: List[str] = []
    params: List[Any] = []
    if space_id:
        clauses.append("space_id = ?")
        params.append(space_id)
    if visible is not None:
        if not visible:
            return {"engine": "opik-local", "total": 0, "by_metric": [],
                    "space_id": space_id}
        marks = ",".join("?" for _ in visible)
        clauses.append(f"space_id IN ({marks})")
        params.extend(visible)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    connection = _connect()
    try:
        rows = connection.execute(
            "SELECT metric, COUNT(*) AS n, AVG(value) AS avg_value, "
            "MIN(value) AS min_value, MAX(value) AS max_value "
            f"FROM llm_eval_scores{where} GROUP BY metric ORDER BY metric",
            params,
        ).fetchall()
    finally:
        connection.close()
    by_metric = [item for item in
                 (summary_row(row) for row in rows) if item]
    return {
        "engine": "opik-local",
        "total": sum(item["count"] for item in by_metric),
        "by_metric": by_metric,
        "space_id": space_id,
    }


__all__ = [
    "SUPPORTED_METRICS",
    "LlmEvalError",
    "score_local",
    "record_score",
    "eval_summary",
]
