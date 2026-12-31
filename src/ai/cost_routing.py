"""第二季 V9：成本智能路由的分级判据（纯函数，可单测穷举）。

设计文档 upgrade2-evidence/v9-design.md §2：分级只用调用前已有的信号，
按序短路；兜底永远是 hard——分级器只放行「明确轻」的活，误判方向是
「该省没省」，绝不把硬活降级。G3（规模）必须先于 G4（轻活形态），
这个顺序由测试锁死。
"""

from __future__ import annotations

from src.ai.context_budget import estimate_tokens

#: G3：估算输入规模超过此值直接按硬任务（长上下文降级最容易翻车）。
HARD_CONTEXT_TOKENS = 4000
#: G4：轻活形态的规模上限（消息 + 历史的估算总量）。
LIGHT_CONTEXT_TOKENS = 800

#: G4 轻活形态关键词（中英）：翻译 / 改写润色 / 摘要总结 / 简单问答寒暄。
#: 只收「形态明确」的词；含糊的请求一律落 G5 硬任务。
LIGHT_INTENT_KEYWORDS = (
    "翻译", "译成", "译为", "改写", "润色", "缩写", "扩写",
    "摘要", "总结一下", "概括", "提炼要点",
    "translate", "rewrite", "polish", "summarize", "summarise",
    "tl;dr", "tldr",
)

GREETINGS = (
    "你好", "您好", "早上好", "下午好", "晚上好", "谢谢", "多谢",
    "hello", "hi", "thanks", "thank you", "good morning",
)


def _has_greeting(text: str) -> bool:
    """Greeting probe: whole-word for ASCII, substring for CJK.

    Raw substring matched ``hi`` inside ``ship``/``this`` and
    ``thanks`` inside ``thanksx``, downgrading short hard
    instructions to the light tier. ASCII greetings must stand
    as words; CJK greetings have no word boundaries to check.
    """
    import re

    for greeting in GREETINGS:
        if greeting.isascii():
            if re.search(r"(?<![a-z])" + re.escape(greeting)
                         + r"(?![a-z])", text):
                return True
        elif greeting in text:
            return True
    return False


def _cost_routing_judge(params: dict) -> dict:
    from src.dual_engine import cost_routing_judgement as contract

    return contract.judge("cost_routing_judgement", params)


def _staged_bool(op, key, probe, stage):
    """Run one old-order probe; return (verdict action, probe exc)."""
    facts: dict = {"op": op}
    probe_exc = None
    try:
        facts[key] = bool(probe())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["outcome"] = "error"
        facts["error_stage"] = stage
        probe_exc = exc
    verdict = _cost_routing_judge(facts)
    return verdict.get("action"), probe_exc


def _expect(action, probe_exc, wanted):
    if action == "raise_probe" and probe_exc is not None:
        raise probe_exc
    if action != wanted:
        raise RuntimeError("成本路由判定核心返回无效结果")


def looks_light(message: str) -> bool:
    """消息是否命中轻活形态：短问候，或含轻活关键词。

    判定唯一权威是 TS 核心
    ``sidecar/src/cost-routing-judgement.ts``（IPC
    ``cost_routing.grade``，global_legacy 信封，
    dual-engine 264A）；本函数只按旧序分阶段探针
    （str(message or "").strip().lower()、空真值、
    len<=12、问候 any、关键词 any），typed facts
    （outcome 枚举、真值/比较布尔、探针错误源）进
    IPC，message 原文/清洗文/异常原文不进 IPC、
    本地回填，核心不可用 fail-closed 抛错绝不编造
    分级。Python 旧判定已删。
    """
    text = None
    facts: dict = {"op": "light_text"}
    probe_exc = None
    try:
        text = str(message or "").strip().lower()
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["outcome"] = "error"
        facts["error_stage"] = "light_normalise"
        probe_exc = exc
    else:
        try:
            facts["is_empty"] = not text
        except BaseException as exc:  # noqa: BLE001 - probe
            facts["outcome"] = "error"
            facts["error_stage"] = "light_empty"
            probe_exc = exc
    action = _cost_routing_judge(facts).get("action")
    if action == "return_false":
        return False
    _expect(action, probe_exc, "probe_len")
    action, probe_exc = _staged_bool(
        "light_len", "within_len", lambda: len(text) <= 12,
        "light_len")
    if action == "probe_greeting":
        action, probe_exc = _staged_bool(
            "light_greeting", "has_greeting",
            lambda: _has_greeting(text),
            "light_greeting")
        if action == "return_true":
            return True
        _expect(action, probe_exc, "probe_keyword")
    else:
        _expect(action, probe_exc, "probe_keyword")
    action, probe_exc = _staged_bool(
        "light_keyword", "has_keyword",
        lambda: any(keyword in text
                    for keyword in LIGHT_INTENT_KEYWORDS),
        "light_keyword")
    if action == "return_true":
        return True
    if action == "return_false":
        return False
    _expect(action, probe_exc, "return_true")
    return True


def grade_turn(
    *,
    explicit_model: bool = False,
    member_task: bool = False,
    prev_turn_used_tools: bool = False,
    message: str = "",
    context_tokens: int | None = None,
) -> str:
    """返回 "pinned" | "hard" | "light"（判据顺序见设计 §2，勿调换）。

    - G0 显式指定模型（用户/Bot 钉了）→ pinned，路由跳过。
    - G1 硬任务入口（V8 编排成员任务等内部正经活）→ hard。
    - G2 上一轮用过工具（工具链上下文延续）→ hard。
    - G3 估算规模 > 4000 token → hard（先于 G4，顺序锁死）。
    - G4 轻活形态且规模 ≤ 800 token → light。
    - G5 其余一切 → hard。

    判定唯一权威是 TS 核心
    ``sidecar/src/cost-routing-judgement.ts``（IPC
    ``cost_routing.grade``，global_legacy 信封，
    dual-engine 264A）；本函数只按旧序分阶段探针
    （三旗真值、context_tokens is None、estimate_tokens、
    阈值比较、looks_light），typed facts 进 IPC，
    message 原文/异常原文不进 IPC，estimate_tokens
    执行留 Python 探针，核心不可用 fail-closed。
    Python 旧判定已删。
    """
    action, probe_exc = _staged_bool(
        "grade_explicit", "is_explicit", lambda: explicit_model,
        "grade_explicit")
    if action == "return_pinned":
        return "pinned"
    _expect(action, probe_exc, "probe_member")
    action, probe_exc = _staged_bool(
        "grade_member", "is_member", lambda: member_task,
        "grade_member")
    if action == "return_hard":
        return "hard"
    _expect(action, probe_exc, "probe_prev")
    action, probe_exc = _staged_bool(
        "grade_prev", "used_tools", lambda: prev_turn_used_tools,
        "grade_prev")
    if action == "return_hard":
        return "hard"
    _expect(action, probe_exc, "probe_context")
    action, probe_exc = _staged_bool(
        "grade_context", "is_none", lambda: context_tokens is None,
        "grade_context")
    if action == "probe_estimate":
        facts: dict = {"op": "grade_estimate"}
        probe_exc = None
        try:
            context_tokens = estimate_tokens(message)
        except BaseException as exc:  # noqa: BLE001 - probe
            facts["outcome"] = "error"
            facts["error_stage"] = "grade_estimate"
            probe_exc = exc
        action = _cost_routing_judge(facts).get("action")
        _expect(action, probe_exc, "probe_hard_limit")
    else:
        _expect(action, probe_exc, "probe_hard_limit")
    action, probe_exc = _staged_bool(
        "grade_hard_limit", "over_hard",
        lambda: context_tokens > HARD_CONTEXT_TOKENS,
        "grade_hard_limit")
    if action == "return_hard":
        return "hard"
    _expect(action, probe_exc, "probe_light_limit")
    action, probe_exc = _staged_bool(
        "grade_light_limit", "within_light",
        lambda: context_tokens <= LIGHT_CONTEXT_TOKENS,
        "grade_light_limit")
    if action == "return_hard":
        return "hard"
    _expect(action, probe_exc, "probe_looks_light")
    is_light = looks_light(message)
    action, probe_exc = _staged_bool(
        "grade_light_result", "is_light", lambda: is_light,
        "grade_light_result")
    if action == "return_light":
        return "light"
    if action == "return_hard":
        return "hard"
    _expect(action, probe_exc, "return_light")
    return "light"
