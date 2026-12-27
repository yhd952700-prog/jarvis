"""对话链路的知识库注入（网关侧，只读调用 ``src.knowledge``）。

职责边界：

* 判断是否有可用知识库（未启用/不可用时直接降级）；
* 检索相关片段，并按固定 token 预算裁剪（绝不把整库塞进提示词）；
* 把片段拼成带编号来源的 system 提示词块；
* 生成响应里的引用元信息；检索失败/弃答时**静默降级**为普通对话，
  但元信息必须说明"本次未使用知识库"及原因。

**为什么不能"有命中就注入"**：top-k 检索总会返回点什么。把凑数片段喂给
模型，会让它基于无关上下文编出 *带引用的错误答案* —— 比不带引用更可信、
也更危险。

**权威判定在知识库侧**（``src.knowledge.abstention``，字段定稿）：

* ``retrieval.status`` 只会是 ``"ok"`` / ``"no_relevant"``；
* ``retrieval.reason`` 三选一：``empty_corpus`` / ``below_threshold`` /
  ``ambiguous``（``status="ok"`` 时为 ``None``）；
* ``no_relevant`` 时 ``retrieval.hits`` 一定是空数组，另有
  ``top_score`` / ``runner_up_score`` / ``thresholds``。

因此本模块的闸门顺序是：

1. ``status == "no_relevant"`` → 一个片段都不注入，``reason`` 原样透传；
2. ``status == "ok"`` → **以知识库判定为准**（它的阈值有评测数据支撑），网关
   只在分数缺失/异常/与状态矛盾时兜底否决；
3. 没有权威字段的旧实现 → 走网关自己的分数门槛，仅作兼容。
   全部闸门判定唯一权威是双引擎 TS 核 ``knowledge-gate.ts``（dual79 A），本模块只抽 typed facts 并应用判定。

三种弃答原因对用户的含义完全不同，文案不能混用：
``empty_corpus`` → "知识库为空"，``below_threshold`` → "未找到相关内容"，
``ambiguous`` → "找到的内容不够确定"。决定理由同时写入日志与元信息
``diagnostics``，便于排查"为什么这次没引用"。

本模块不修改 ``src.knowledge``；检索依赖真实 embedding provider，任何
不可用/异常都只降级、不伪造结果。
"""

from __future__ import annotations

import logging
import os
import threading
import weakref
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

from ..ai.context_budget import estimate_tokens
from src.common.knowledge_value import (
    clean_knowledge_source, clean_metadata, judged_count_or_zero,
    judged_identity_or_empty, judged_qualified_indices,
    judged_text_or_empty,
)
from src.common.upgrade_value import judged_flag

logger = logging.getLogger("jarvis.gateway.knowledge_context")

#: 注入提示词的上下文上限（token，与全项目统一的 ``estimate_tokens`` 同口径）。
KNOWLEDGE_MAX_CONTEXT_TOKENS = 600

#: 单条片段注入上限（字符，先做粗截断，再按 token 预算精截）。
_MAX_SNIPPET_CHARS = 800

#: 截断后正文至少保留的字符数：预算不足以容纳标题加这点正文时直接停止。
_MIN_BLOCK_BODY_CHARS = 40

#: 返回给客户端的引用片段预览上限。
_CITATION_PREVIEW_CHARS = 200

_DEFAULT_TOP_K = 4

#: 网关侧兜底门槛 env 名（只在检索侧没有权威判定时使用，兼容旧
#: 实现）。门槛默认值、解析与全部闸门判定唯一权威是双引擎 TS 核
#: ``sidecar/src/knowledge-gate.ts``（IPC ``knowledge.gate``，dual79 A）；
#: 本模块只读 env 原始值、抽 typed facts、应用判定，旧 Python 判定
#: 已删。核不可用 fail-closed：不注入、不编造判定。
_MIN_SCORE_ENV = "JARVIS_CHAT_KNOWLEDGE_MIN_SCORE"
_MIN_MARGIN_ENV = "JARVIS_CHAT_KNOWLEDGE_MIN_MARGIN"

#: 三种弃答原因对用户的含义完全不同，文案不可混用。
_ABSTAIN_MESSAGES = {
    "empty_corpus": "知识库为空（暂无可检索文档）",
    "below_threshold": "未找到相关内容",
    "ambiguous": "找到的内容不够确定",
}

_NEGATIVE_FLAGS = ("no_relevant", "no_relevant_content", "no_answer",
                   "not_relevant")
_HAS_KEYS = ("has_relevant", "has_relevance", "relevant")


def _codepoints(text: str) -> list:
    return [ord(ch) for ch in text]


def _text_fact(value: Any) -> dict[str, Any]:
    """状态/原因 typed fact：只认真文本，容器绝不 repr 进 IPC。"""
    return {"kind": "str",
            "codepoints": _codepoints(judged_text_or_empty(value)[:256])}


def _value_fact(value: Any) -> dict[str, Any]:
    """分数 typed fact：kind 标签 + 数值/码点 + 真值，原文不进 IPC。"""
    truthy = bool(value)
    if value is None:
        return {"kind": "none", "truthy": False}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value, "truthy": truthy}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value), "truthy": truthy}
    if isinstance(value, float):
        if value != value:
            encoded: Any = {"special": "nan"}
        elif value == float("inf"):
            encoded = {"special": "inf"}
        elif value == float("-inf"):
            encoded = {"special": "-inf"}
        elif value == 0.0 and str(value).startswith("-"):
            encoded = {"special": "-0"}
        else:
            encoded = value
        return {"kind": "float", "value": encoded, "truthy": truthy}
    if isinstance(value, str):
        return {"kind": "str", "codepoints": _codepoints(value),
                "truthy": truthy}
    return {"kind": "other", "truthy": truthy}


def _decode_float(fact: Any) -> float:
    if isinstance(fact, dict):
        return {"nan": float("nan"), "inf": float("inf"),
                "-inf": float("-inf"), "-0": -0.0}.get(
                    fact.get("special"), float("nan"))
    if isinstance(fact, bool) or not isinstance(fact, (int, float)):
        return float("nan")
    return float(fact)


def _decode_value(fact: Any, original: Any) -> Any:
    """把 TS 回显的 top/runner-up fact 还原成原值形状（诊断用）。"""
    if not isinstance(fact, dict):
        return fact
    kind = fact.get("kind")
    if kind == "none":
        return None
    if kind == "bool":
        return fact.get("value") is True
    if kind == "int":
        value = fact.get("value")
        if isinstance(value, str) and len(value) <= 20:
            try:
                return int(value)
            except ValueError:
                return None
        return None
    if kind == "float":
        return _decode_float(fact.get("value"))
    if kind == "str":
        points = fact.get("codepoints")
        if not isinstance(points, list) or len(points) > 4096:
            return ""
        return "".join(chr(cp) for cp in points
                       if type(cp) is int and 0 <= cp <= 0x10FFFF)
    return original if isinstance(original, (int, float)) \
        and not isinstance(original, bool) else None


def _env_fact(name: str) -> Any:
    raw = os.environ.get(name)
    return None if raw is None else _codepoints(raw)


def _log_env_invalid(verdict: dict[str, Any]) -> None:
    invalid = verdict.get("env_invalid") or []
    for name, key, bad in (
        (_MIN_SCORE_ENV, "min_score", invalid[0] if len(invalid) > 0 else False),
        (_MIN_MARGIN_ENV, "min_margin",
         invalid[1] if len(invalid) > 1 else False),
    ):
        if bad:
            logger.warning(
                "knowledge_context: invalid %s=%r, falling back to %s",
                name,
                (os.environ.get(name) or "").strip(),
                _decode_float(verdict.get(key)),
            )


def _gate_call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    """调 TS 闸门核；分数溢出按旧契约抛 OverflowError，其余失败上抛
    由调用方 fail-closed 降级，绝不回落本地判定。"""
    from src.dual_engine.knowledge_gate import (
        GLOBAL_SPACE,
        KnowledgeGateRefusalError,
        default_client,
    )

    try:
        verdict = default_client().call(method, GLOBAL_SPACE, params)
    except KnowledgeGateRefusalError as exc:
        if exc.reason == "score_overflow":
            raise OverflowError(str(exc)) from exc
        raise
    _log_env_invalid(verdict)
    return verdict


def _gate_config() -> dict[str, Any]:
    return _gate_call("config", {
        "min_score_env": _env_fact(_MIN_SCORE_ENV),
        "min_margin_env": _env_fact(_MIN_MARGIN_ENV),
    })


def _container_fact(container: dict[str, Any]) -> dict[str, Any]:
    return {
        "negative_flags": [bool(container.get(key))
                           for key in _NEGATIVE_FLAGS],
        "has_false": [container.get(key) is False for key in _HAS_KEYS],
        "status": _text_fact(container.get("status")),
        "reason": _text_fact(container.get("reason")),
    }


def _gate_verdict(
    result: dict[str, Any],
    retrieval: dict[str, Any] | None,
    hits: list[dict[str, Any]],
) -> dict[str, Any]:
    containers = [result]
    if isinstance(retrieval, dict):
        containers.append(retrieval)
    retrieval_fact = None
    if isinstance(retrieval, dict):
        raw_reason = retrieval.get("reason")
        retrieval_fact = {
            "status": _text_fact(retrieval.get("status")),
            "reason": (
                {"kind": "none"} if raw_reason is None
                else {"kind": "str",
                      "codepoints": _codepoints(
                          judged_text_or_empty(raw_reason)[:256])}
            ),
            "top_score": _value_fact(retrieval.get("top_score")),
            "runner_up_score": _value_fact(retrieval.get("runner_up_score")),
        }
    return _gate_call("gate", {
        "min_score_env": _env_fact(_MIN_SCORE_ENV),
        "min_margin_env": _env_fact(_MIN_MARGIN_ENV),
        "retrieval": retrieval_fact,
        "containers": [_container_fact(c) for c in containers],
        "hits": [_value_fact(hit.get("score")) for hit in hits],
    })


def _truncate(text: str, limit: int) -> str:
    text = text or ""
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def _truncate_to_tokens(text: str, limit: int) -> str:
    """把文本截到 token 预算内（``estimate_tokens`` 单调，二分安全）。"""
    text = text or ""
    if limit <= 0:
        return ""
    if estimate_tokens(text) <= limit:
        return text
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if estimate_tokens(text[:mid]) <= limit:
            low = mid
        else:
            high = mid - 1
    return text[:low].rstrip()


def _source_of(hit: Dict[str, Any]) -> Dict[str, Any]:
    """引用投影判定唯一权威 clean_knowledge_source。"""
    return clean_knowledge_source(hit, _CITATION_PREVIEW_CHARS)


def _not_used(
    reason: str, human_reason: str, diagnostics: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    return {
        "used": False,
        "reason": reason,
        "decision": reason,
        "message": f"本次未使用知识库：{human_reason}",
        "sources": [],
        "context": "",
        "context_tokens": 0,
        "hits": 0,
        "diagnostics": dict(diagnostics or {}),
    }


#: 弃答时也要给模型的指令：没有资料就明说，不许用自身记忆补数字/结论。
#: 这不是“注入片段”（used 仍为 False），而是把“知识库里没有”变成可执行的回答约束。
_NO_KNOWLEDGE_INSTRUCTION = (
    "\n\n[知识库检索结果]\n"
    "本次没有检索到与该问题相关的资料。\n"
    "如果用户的问题需要依据知识库/文档内容回答，请直接说明“知识库中没有找到相关内容”，"
    "不要猜测，也不要用模型自身记忆补全数字、步骤或结论；"
    "如果只是普通闲聊，可以正常回答，但不要声称内容来自知识库。\n"
    "[知识库检索结果结束]"
)


def _abstained(
    reason: str, human_reason: str, diagnostics: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """``used=False`` 的弃答结果，但带上“没有资料”的模型指令。"""
    result = _not_used(reason, human_reason, diagnostics)
    result["context"] = _NO_KNOWLEDGE_INSTRUCTION
    result["context_tokens"] = max(1, estimate_tokens(_NO_KNOWLEDGE_INSTRUCTION))
    return result


def _retrieval_info(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    retrieval = result.get("retrieval")
    return retrieval if isinstance(retrieval, dict) else None


def _scope_for_principal(
    principal: Optional[str], space_id: Optional[str] = None
):
    """把调用者账号映射成知识库检索范围；没有账号内核时退化为"只有自己"。

    知识库是账号自有资产：主账号与成员一样只检索自己的文档（外加单机老
    部署的无归属历史），不聚合子账号资料。这样成员资料不会被混进主账号的
    回答，也让"检索不串"与删除边界同口径。``space_id`` 是聊天入口已
    服务端校验的 Space 上下文：给定（含 ``""``）时精确过滤，
    global_legacy 不进 Space；省略时成员只看 global_legacy、
    根/零账号不限域（owner 命中不绕成员门）。无 principal 时 fail-closed 只看
    global_legacy，绝不全局检索他人文档。
    """
    from src.knowledge.documents import KnowledgeScope

    cleaned_space = None if space_id is None else \
        judged_identity_or_empty(space_id)
    principal = judged_identity_or_empty(principal)
    if not principal:
        return KnowledgeScope(
            principal="",
            owners=(),
            include_unowned=True,
            owns_legacy=False,
            space_id="" if cleaned_space is None else cleaned_space,
        )

    try:
        from src.kernels.identity import get_identity_manager

        manager = get_identity_manager()
        node = manager.get_account(principal)
        standalone = node is None and not manager.account_nodes()
    except Exception:
        node = None
        standalone = False
    if node is None:
        return KnowledgeScope(
            principal=principal,
            owners=(principal,),
            include_unowned=True,
            owns_legacy=True,
            unowned_writes=True,
            space_id=cleaned_space if (
                cleaned_space is not None or standalone) else "",
        )
    if node.is_root:
        return KnowledgeScope(
            principal=principal,
            owners=(principal,),
            include_unowned=True,
            owns_legacy=True,
            space_id=cleaned_space,
        )
    return KnowledgeScope(
        principal=principal,
        owners=(principal,),
        include_unowned=False,
        owns_legacy=False,
        space_id="" if cleaned_space is None else cleaned_space,
    )


def build_knowledge_context(
    query: str,
    enabled: Optional[bool] = None,
    principal: Optional[str] = None,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """检索与 ``query`` 相关的知识片段，返回注入用的上下文与引用。

    ``enabled=False`` 时完全跳过（用户显式关闭）。``enabled=None`` 时自动：
    知识库可用才检索；空库/弃答由知识库侧的 ``retrieval`` 判定并原样透传。
    ``principal`` 是经核验的令牌主体：每个账号只检索自己的文档（主账号也
    不聚合子账号资料）；缺省时 fail-closed 只看 global_legacy。
    ``space_id`` 为聊天入口已校验的 Space 上下文。任何失败都返回
    ``used=False`` 并说明原因，不抛异常、不影响普通对话。
    """
    if enabled is not None and not judged_flag(enabled):
        return _not_used("disabled_by_user", "用户已关闭本次检索")

    try:
        from src.knowledge.documents import get_knowledge_service

        service = get_knowledge_service()
        status = service.status()
    except Exception as exc:  # 知识库模块不可用：静默降级
        logger.warning("knowledge_context: status unavailable: %s", exc, exc_info=True)
        return _not_used("unavailable", "知识库暂时不可用，本次没有参考它。")

    if not isinstance(status, dict) or not judged_flag(status.get("enabled")):
        reason = judged_text_or_empty(
            status.get("reason"))[:500] if isinstance(status, dict) else ""
        reason = reason or "知识库不可用"
        logger.info("knowledge_context: not enabled: %s", reason)
        # MEM-020：不能只说"不可用"。把服务端真实原因（未配置 / 维度或模型
        # 错配 / 向量库故障）原样带给用户，否则"没查"会被误当成"查了没找到"。
        human = (
            reason
            if reason.startswith("知识库未启用")
            else f"知识库未启用，原因：{reason}"
        )
        return _not_used("unavailable", human)

    try:
        # 相关度阈值归知识库侧（有评测数据支撑），网关不再混入自己的门槛。
        # 唯一例外：显式声明接受 0 分（zero-vector 测试 provider）时传 0.0，
        # 这是知识库文档里约定的测试逃生门；零门槛判定由 TS 核给出。
        # 核不可用 fail-closed：不检索、不注入、不编造判定。
        threshold = 0.0 if _gate_config().get("zero_threshold") else None
    except OverflowError:
        raise
    except Exception as exc:  # 闸门核不可用：静默降级，不注入
        logger.warning(
            "knowledge_context: gate core unavailable: %s", exc, exc_info=True)
        return _not_used("unavailable", "知识库暂时不可用，本次没有参考它。")

    try:
        result = service.search(
            query,
            top_k=_DEFAULT_TOP_K,
            threshold=threshold,
            scope=_scope_for_principal(principal, space_id),
        )
    except Exception as exc:  # 检索失败：静默降级，但记录真实原因
        logger.warning("knowledge_context: retrieval failed: %s", exc, exc_info=True)
        return _not_used("error", "检索暂时失败，本次没有参考知识库。")

    if not isinstance(result, dict):
        return _not_used("error", "检索暂时失败，本次没有参考知识库。")
    retrieval = _retrieval_info(result)
    raw_hits = result.get("hits")
    if raw_hits is None and retrieval is not None:
        # 契约里的 ``retrieval.hits`` 与顶层 ``hits`` 是同一份列表。
        raw_hits = retrieval.get("hits")
    hits: List[Dict[str, Any]] = [
        hit for hit in raw_hits if isinstance(hit, dict)
    ] if isinstance(raw_hits, list) else []
    try:
        verdict = _gate_verdict(result, retrieval, hits)
    except OverflowError:
        raise
    except Exception as exc:  # 闸门核不可用：fail-closed 不注入
        logger.warning(
            "knowledge_context: gate core unavailable: %s", exc, exc_info=True)
        return _not_used("unavailable", "知识库暂时不可用，本次没有参考它。")

    outcome = str(verdict.get("outcome") or "")
    if verdict.get("gate") == "knowledge":
        # ---- 权威判定：以知识库侧为准（TS 核归一） ----
        thresholds = retrieval.get("thresholds") if retrieval else None
        diagnostics = {
            "gate": "knowledge",
            "retrieval_status": verdict.get("verdict_status"),
            "retrieval_reason": verdict.get("verdict_reason"),
            "candidates": len(hits),
            "top_score": _decode_value(
                verdict.get("top_score"),
                retrieval.get("top_score") if retrieval else None),
            "runner_up_score": _decode_value(
                verdict.get("runner_up_score"),
                retrieval.get("runner_up_score") if retrieval else None),
            "thresholds": clean_metadata(thresholds)
            if isinstance(thresholds, dict) else {},
        }
        if outcome == "authoritative_no_relevant":
            reason = verdict.get("reason")
            if reason not in _ABSTAIN_MESSAGES:
                reason = "below_threshold"
            logger.info(
                "knowledge injection skipped: gate=knowledge reason=%s "
                "top_score=%s runner_up=%s candidates=%d",
                reason,
                diagnostics["top_score"],
                diagnostics["runner_up_score"],
                len(hits),
            )
            return _abstained(reason, _ABSTAIN_MESSAGES[reason], diagnostics)
        # status=ok：不再用网关门槛二次否决（两套分数尺度不同），
        # 网关只在数据不可用时兜底（inconsistent / score_anomaly）。
        if outcome == "inconsistent":
            logger.warning(
                "knowledge_context: retrieval status=ok but hits empty; skipping"
            )
            return _not_used(
                "inconsistent", "检索结果标记为相关但没有任何片段", diagnostics
            )
        if outcome == "score_anomaly":
            logger.warning(
                "knowledge_context: retrieval status=ok but scores unusable; skipping"
            )
            return _not_used(
                "score_anomaly", "检索结果的相关度分数缺失或异常", diagnostics
            )
        qualified = [hits[i] for i in judged_qualified_indices(
            verdict.get("qualified_indices"), len(hits))]
        score_diagnostics = diagnostics
    else:
        # ---- 兼容旧实现：没有权威 status，才启用网关自己的门槛 ----
        candidate_diagnostics = {"candidates": len(hits), "gate": "gateway"}
        if outcome == "legacy_no_relevant":
            logger.info(
                "knowledge injection skipped: gate=gateway legacy=no_relevant "
                "candidates=%d",
                len(hits),
            )
            return _abstained("no_relevant", "未找到相关内容", candidate_diagnostics)

        top = _decode_float(verdict.get("top_score"))
        runner = verdict.get("runner_up_score")
        score_diagnostics = {
            "candidates": len(hits),
            "top_score": round(top, 6),
            "runner_up_score": (
                round(_decode_float(runner), 6) if runner is not None else None
            ),
            "min_score": _decode_float(verdict.get("min_score")),
            "min_margin": _decode_float(verdict.get("min_margin")),
            "gate": "gateway",
        }
        if outcome in ("low_score", "ambiguous"):
            decision = outcome
            min_score = score_diagnostics["min_score"]
            top_rounded = score_diagnostics["top_score"]
            runner_up = score_diagnostics["runner_up_score"]
            if decision == "ambiguous":
                human_reason = (
                    f"未找到足够相关的内容（最高分 {top_rounded} 与次高 {runner_up} 分差 "
                    f"小于 {score_diagnostics['min_margin']}，候选无区分度）"
                )
            else:
                human_reason = (
                    f"未找到足够相关的内容（最高分 {top_rounded} 低于门槛 {min_score}）"
                )
            logger.info(
                "knowledge injection skipped: gate=gateway decision=%s "
                "top_score=%s runner_up=%s min_score=%s min_margin=%s candidates=%d",
                decision,
                top_rounded,
                runner_up,
                min_score,
                score_diagnostics["min_margin"],
                len(hits),
            )
            return _abstained(decision, human_reason, score_diagnostics)

        # 通过保险后只注入 TS 核判定的合格下标，绝不拿低分片段凑数。
        qualified = [hits[i] for i in judged_qualified_indices(
            verdict.get("qualified_indices"), len(hits))]

    # 按 token 预算拼装：与裁剪/配额/账本共用 ``estimate_tokens``。固定外壳
    # 与片段分隔符也占预算，先预留出来，保证最终 context_tokens 不超上限。
    _context_prefix = (
        "\n\n[知识库上下文]\n"
        "以下是与用户问题相关的资料片段。\n"
        "规则：\n"
        "1. 只能依据这些片段回答，不要使用片段之外的记忆、常识或推测补全；\n"
        "2. 使用了某条资料时，用来源编号标注（例如 [1]）；\n"
        "3. 如果片段中没有能回答问题的信息，直接回答“知识库中没有找到相关内容”，"
        "不要猜测，也不要编造数字、步骤或结论。\n\n"
    )
    _context_suffix = "\n[知识库上下文结束]"
    overhead_tokens = (
        estimate_tokens(_context_prefix)
        + estimate_tokens(_context_suffix)
        # 片段间 "\n\n" 分隔符：最多 top_k 段，每条 ≤1 token。
        + _DEFAULT_TOP_K
    )
    block_budget = max(0, KNOWLEDGE_MAX_CONTEXT_TOKENS - overhead_tokens)

    blocks: List[str] = []
    sources: List[Dict[str, Any]] = []
    used_tokens = 0
    for hit in qualified:
        raw_text = hit.get("text")
        text = _truncate(raw_text if isinstance(raw_text, str) else "",
                         _MAX_SNIPPET_CHARS)
        if not text:
            continue
        # 引用标签必须与 sources 的下标一一对应（len(blocks) + 1）：跳过空
        # 片段时编号不得移位，否则客户端把回复中的 [N] 映射回 sources[N-1]
        # 时会展示错误的命中块。
        index = len(blocks) + 1
        source = _source_of(hit)
        header = (
            f"[{index}] 文档={source['document_id']} "
            f"片段={source['chunk_index']} 相关度={source['score']}"
        )
        block = f"{header}\n{text}"
        block_tokens = estimate_tokens(block)
        if used_tokens + block_tokens > block_budget:
            remaining = block_budget - used_tokens
            # 预算不足以容纳标题+正文时停止；绝不为了凑数而破坏边界。
            if remaining < estimate_tokens(header) + _MIN_BLOCK_BODY_CHARS:
                break
            block = _truncate_to_tokens(block, remaining)
        blocks.append(block)
        sources.append(source)
        used_tokens += estimate_tokens(block)
        if used_tokens >= block_budget:
            break

    if not blocks:
        return _abstained("no_relevant", "未找到相关内容", score_diagnostics)

    context = _context_prefix + "\n\n".join(blocks) + _context_suffix
    context_tokens = max(1, estimate_tokens(context))

    score_diagnostics["injected"] = len(sources)
    logger.info(
        "knowledge injection applied: decision=inject hits=%d top_score=%s "
        "runner_up=%s context_tokens=%d",
        len(sources),
        score_diagnostics["top_score"],
        score_diagnostics["runner_up_score"],
        context_tokens,
    )
    return {
        "used": True,
        "reason": "",
        "decision": "inject",
        "message": f"本次使用知识库：{len(sources)} 个片段",
        "sources": sources,
        "context": context,
        "context_tokens": context_tokens,
        "hits": len(sources),
        "diagnostics": score_diagnostics,
    }


#: 每个 assistant 实例一把提示词锁（不同会话互不阻塞）。弱引用键保证
#: 会话实例被移除后锁也随之回收，不会无限增长。
_PROMPT_LOCKS: "weakref.WeakKeyDictionary[Any, Any]" = weakref.WeakKeyDictionary()
_PROMPT_LOCKS_GUARD = threading.Lock()


_PROMPT_LOCK_FALLBACK = threading.RLock()


def _prompt_lock(assistant: Any):
    with _PROMPT_LOCKS_GUARD:
        try:
            lock = _PROMPT_LOCKS.get(assistant)
        except TypeError:
            # Non-weakref-able assistant (__slots__/dict/list): one shared
            # fallback lock still excludes, never crashes the turn.
            return _PROMPT_LOCK_FALLBACK
        if lock is None:
            # 必须可重入：对话链路在同一线程嵌套进入
            # knowledge_prompt -> _bot_prompt，两者共用这把锁且都持锁
            # 跨 yield。普通 Lock 会让同线程第二次取锁永久自死锁
            # （449：Bot 会话 + 知识库自动检索时整轮静默挂死、
            # 上游请求永不发出、usage calls=0）。RLock 仍排除其他
            # 线程，只放行同线程嵌套。
            lock = threading.RLock()
            try:
                _PROMPT_LOCKS[assistant] = lock
            except TypeError:
                return _PROMPT_LOCK_FALLBACK
        return lock


@contextmanager
def knowledge_prompt(assistant: Any, knowledge: Dict[str, Any]):
    """在调用期间把知识上下文临时追加到 assistant 的 system prompt。

    ``JarvisAssistant`` 的 system prompt 是实例属性；本模块只能在网关侧拼接，
    因此调用前后恢复原值，避免污染后续轮次。测试替身没有该属性时直接透传。
    """
    # ``used=False`` 但有 context 的情况是“弃答指令”：知识库没找到时要让模型
    # 明确说没找到，而不是用自己的记忆编一个答案。
    if not isinstance(knowledge, dict):
        yield
        return
    context = knowledge.get("context")
    if not isinstance(context, str) or not context:
        yield
        return
    if not knowledge.get("used") and not context:
        yield
        return
    original = getattr(assistant, "system_prompt", None)
    if not isinstance(original, str):
        yield
        return
    lock = _prompt_lock(assistant)
    with lock:
        assistant.system_prompt = original + "\n\n" + context
        try:
            yield
        finally:
            assistant.system_prompt = original


def public_metadata(knowledge: Dict[str, Any]) -> Dict[str, Any]:
    """响应中可见的知识库元信息（始终存在，说明本次是否使用）。"""
    if not isinstance(knowledge, dict):
        knowledge = {}
    sources = knowledge.get("sources")
    diagnostics = knowledge.get("diagnostics")
    return {
        "used": judged_flag(knowledge.get("used")),
        "reason": judged_text_or_empty(knowledge.get("reason"))[:256],
        "decision": judged_text_or_empty(knowledge.get("decision"))[:256],
        "message": judged_text_or_empty(knowledge.get("message"))[:1000],
        "context_tokens": judged_count_or_zero(
            knowledge.get("context_tokens")),
        "hits": judged_count_or_zero(knowledge.get("hits")),
        "sources": [clean_knowledge_source(src)
                    for src in sources[:100] if isinstance(src, dict)]
        if isinstance(sources, list) else [],
        # 排查“为什么这次没引用”的依据：候选数、最高分/次高/门槛/分差。
        "diagnostics": clean_metadata(diagnostics)
        if isinstance(diagnostics, dict) else {},
    }
