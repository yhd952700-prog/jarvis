"""外部请求分诊语义（CAP-02 唯一权威）。

新邮件/渠道消息到达后的分类、要点、回复草稿与待办建议只在这里
判定，网关层只做 HTTP/权限/持久化适配，不复制分类规则。

口径：
* 分类是确定性规则（``method="rule"`` 如实标注），不冒充模型
  判断；模型摘要是调用方注入点（同 ``email_rules`` 的
  ``summarizer=None`` 口径），没模型就不编摘要。
* 正文是不可信外部资料：经 ``governance_control`` 注入检查，
  ``may_execute`` 恒 False；指令性文本只升 ``needs_owner_attention``
  旗标，绝不进草稿/待办当动作执行。
* 要点先过凭据 scrub，密钥形状的字符串不落分诊记录。
* 草稿只是可编辑的确认收到模板，不承诺价格/交期/折扣等未核实
  事实；垃圾/系统类不生成草稿与待办。
* 对外发送不在本模块：发送恒走审批（网关层消费审批单后才发）。

双引擎 117A：分诊判定（类别权重与平局序、other 回落、
reasons 针选取、priority、points 计划、draft/todo 变体与
subject 截断）唯一权威在 TS 核心
sidecar/src/inbox-triage.ts（IPC inbox.triage，
global_legacy 信封），本模块只提取 typed facts（逐针命中
位置码、高优先提示命中布尔、instruction_like、句数、标题
在位）并按索引/变体本地回填 reasons/points/draft/todo
文案——sender/title/text/channel 原文与针文案不进 IPC。
针表在本模块仅作提取探针；权重/平局/priority 口径已删、
只在 TS。核心不可用 fail-closed 抛错，不编造分诊。注入
检查、凭据 scrub、句切分提取留 Python。
"""
from __future__ import annotations

import re
from typing import Any

CATEGORIES = ("inquiry", "supplier", "system", "spam", "other")
PRIORITIES = ("high", "normal", "low")

# 提取探针表：(类别, 关键词/正则)。顺序与 TS 核心规则序
# 一致（平局裁决序在 TS）；权重口径只在 TS，本表不带权重。
_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("spam", (
        "unsubscribe", "退订", "winner", "中奖", "free prize", "免费领取",
        "lottery", "click here to claim", "限时优惠", "newsletter",
        "% off", "discount offers", "恭喜中奖",
    )),
    ("system", (
        "no-reply", "noreply", "do not reply", "请勿回复", "automated",
        "系统通知", "系统自动", "security alert", "安全提醒",
        "workflow run failed", "ci failed", "额度提醒", "notification",
    )),
    ("supplier", (
        "our quotation", "supplier quotation", "报价单", "我方报价",
        "unit price", "单价", "lead time", "交期", "shipment",
        "tracking number", "invoice attached", "已发货", "起订量",
    )),
    ("inquiry", (
        "rfq", "quotation request", "price inquiry", "询盘", "请报价",
        "best price", "wholesale price", "moq", "采购", "bulk order",
        "order of", "per unit", "exw 价格", "报 exw",
    )),
]

_HIGH_HINTS = ("urgent", "紧急", "asap", "deadline", "截止", "failed",
               "失败", "security alert", "安全提醒")


def _sentences(text: str) -> list[str]:
    """句切分提取（判定取哪几句、截多长归 TS 核心）。"""
    raw = " ".join(text.split()) if type(text) is str else ""
    return [s.strip() for s in re.split(r"(?<=[.!?。！？])\s+", raw)
            if s.strip()]


def _points(verdict: dict[str, Any], title: str,
            sentences: list[str]) -> list[str]:
    """要点回填：TS 计划定句数/截断/标题回落，scrub 留本地。"""
    from src.ai.governance_control import scrub_credentials

    points: list[str] = []
    for sentence in sentences[:verdict["point_sentence_count"]]:
        clean, _findings = scrub_credentials(sentence)
        points.append(clean[:verdict["point_max_len"]])
    if verdict["point_fallback_title"]:
        clean, _findings = scrub_credentials(str(title))
        points.append(clean[:verdict["point_max_len"]])
    return points


def _subject_quote(title: Any, subject_max: int) -> str:
    """Greeting-draft subject reference: scrubbed, single-line.

    The title is untrusted external text; raw it injected extra
    lines (``RFQ\\nBcc: ...``), control characters, and
    credential-shaped strings into the outbound greeting draft,
    and a stored non-string title rode as its repr. Scrub
    credentials (same as points), then the welcome authority
    collapses/bounds it; bad titles read as no reference.
    """
    from src.ai.governance_control import scrub_credentials
    from src.common.welcome_value import greeting_quote_or_empty

    if not isinstance(title, str):
        return ""
    clean, _findings = scrub_credentials(title)
    return greeting_quote_or_empty(clean, subject_max)


def _draft(variant: str, title: str, subject_max: int) -> str:
    if not variant:
        return ""
    subject = _subject_quote(title, subject_max)
    ref = f' regarding "{subject}"' if subject else ""
    if variant == "inquiry":
        return (f"Hello, thank you for your inquiry{ref}. "
                "We have received your message and will review the "
                "details and reply shortly. Could you please confirm "
                "the quantity, destination, and any specifications "
                "so we can prepare an accurate response?")
    if variant == "supplier":
        return (f"Hello, thank you for the update{ref}. "
                "We have received it and will review and confirm "
                "shortly.")
    return (f"Hello, thank you for your message{ref}. "
            "We have received it and will get back to you shortly.")


def _todo(variant: str, title: str, subject_max: int) -> str:
    subject = _subject_quote(title, subject_max)
    if variant == "inquiry":
        return f"核对询盘要点并准备报价回复：{subject}"
    if variant == "supplier":
        return f"核对供应商来信并确认下一步：{subject}"
    if variant == "system":
        return f"查看系统通知是否需要处理：{subject}"
    if variant == "other":
        return f"查看并回复外部消息：{subject}"
    return ""


def classify_message(*, sender: str = "", title: str = "", text: str = "",
                     channel: str = "") -> dict[str, Any]:
    """分类一条外部消息。纯函数：不落盘、不发送、不执行正文指令。

    判定归 TS 核心（inbox.triage）；本函数只做 typed facts
    提取与文案回填，核心不可用 fail-closed。"""
    from src.ai.governance_control import inspect_external_content
    from src.dual_engine import inbox_triage as contract

    from src.common.triage_value import (judged_classify_input,
                                         judged_triage_verdict,
                                         triage_haystack_or_empty)

    judged = judged_classify_input(sender, title, text, channel)
    sender, title, text, channel = (judged["sender"], judged["title"],
                                    judged["text"], judged["channel"])
    inspection = inspect_external_content(
        f"{title}\n{text}", source=f"inbox:{channel or 'external'}")
    hay_title = triage_haystack_or_empty(f"{sender}\n{title}")
    hay_text = triage_haystack_or_empty(text)
    needle_hits = [
        [2 if triage_haystack_or_empty(needle) in hay_title
         else 1 if triage_haystack_or_empty(needle) in hay_text else 0
         for needle in needles]
        for _category, needles in _RULES
    ]
    hay = triage_haystack_or_empty(f"{title}\n{text}")
    sentences = _sentences(text)
    high_hits = [triage_haystack_or_empty(hint) in hay
                 for hint in _HIGH_HINTS]
    verdict = judged_triage_verdict(
        contract.judge("classify", contract.GLOBAL_SPACE, {
            "needle_hits": needle_hits,
            "high_hits": high_hits,
            "instruction_like": inspection["instruction_like"] is True,
            "sentence_count": len(sentences),
            "title_present": bool(title),
        }),
        needle_counts=[len(needles) for _c, needles in _RULES],
        sentence_count=len(sentences), title_present=bool(title),
        instruction_like=inspection["instruction_like"] is True,
        any_high=any(high_hits))
    category = verdict["category"]
    if verdict["reason_kind"] == "hits":
        needles = dict(_RULES)[category]
        reasons = [f"命中{category}规则："
                   f"{', '.join(needles[i] for i in verdict['reason_needle_indices'])}"]
    else:
        reasons = ["未命中询盘/供应商/系统/垃圾规则，归其他"]
    if verdict["instruction_reason"]:
        reasons.append("正文含指令性文本：只作参考资料，已旗标待机主注意")
    return {
        "category": category,
        "priority": verdict["priority"],
        "reasons": reasons,
        "points": _points(verdict, title, sentences),
        "draft_reply": _draft(verdict["draft_variant"], title,
                              verdict["subject_max"]),
        "todo": _todo(verdict["todo_variant"], title,
                      verdict["subject_max"]),
        "method": "rule",
        "injection": inspection,
        "needs_owner_attention": verdict["needs_owner_attention"],
    }


__all__ = ["CATEGORIES", "PRIORITIES", "classify_message"]
