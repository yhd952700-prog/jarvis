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
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

CATEGORIES = ("inquiry", "supplier", "system", "spam", "other")
PRIORITIES = ("high", "normal", "low")

# 规则表：(类别, 权重, 关键词/正则)。标题与发件人命中权重更高。
# 顺序即平局裁决序：垃圾/系统先于询盘，避免促销邮件里的
# "price" 把垃圾判成询盘；供应商报价单含 price 须先于询盘。
_RULES: List[Tuple[str, int, Tuple[str, ...]]] = [
    ("spam", 3, (
        "unsubscribe", "退订", "winner", "中奖", "free prize", "免费领取",
        "lottery", "click here to claim", "限时优惠", "newsletter",
        "% off", "discount offers", "恭喜中奖",
    )),
    ("system", 3, (
        "no-reply", "noreply", "do not reply", "请勿回复", "automated",
        "系统通知", "系统自动", "security alert", "安全提醒",
        "workflow run failed", "ci failed", "额度提醒", "notification",
    )),
    ("supplier", 3, (
        "our quotation", "supplier quotation", "报价单", "我方报价",
        "unit price", "单价", "lead time", "交期", "shipment",
        "tracking number", "invoice attached", "已发货", "起订量",
    )),
    ("inquiry", 3, (
        "rfq", "quotation request", "price inquiry", "询盘", "请报价",
        "best price", "wholesale price", "moq", "采购", "bulk order",
        "order of", "per unit", "exw 价格", "报 exw",
    )),
]

_HIGH_HINTS = ("urgent", "紧急", "asap", "deadline", "截止", "failed",
               "失败", "security alert", "安全提醒")
_POINT_MAX = 5
_POINT_LEN = 160


def _score(sender: str, title: str, text: str) -> Dict[str, Tuple[int, List[str]]]:
    hay_title = f"{sender}\n{title}".lower()
    hay_text = text.lower()
    scores: Dict[str, Tuple[int, List[str]]] = {}
    for category, weight, needles in _RULES:
        total = 0
        hits: List[str] = []
        for needle in needles:
            if needle in hay_title:
                total += weight + 1
                hits.append(needle)
            elif needle in hay_text:
                total += weight
                hits.append(needle)
        if total:
            scores[category] = (total, hits)
    return scores


def _points(title: str, text: str) -> List[str]:
    """要点：标题 + 正文前几句（凭据 scrub 后截断），不编造。"""
    from src.ai.governance_control import scrub_credentials

    raw = " ".join(str(text or "").split())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s+", raw)
                 if s.strip()]
    points: List[str] = []
    for sentence in sentences[:_POINT_MAX]:
        clean, _findings = scrub_credentials(sentence)
        points.append(clean[:_POINT_LEN])
    if not points and title:
        clean, _findings = scrub_credentials(str(title))
        points.append(clean[:_POINT_LEN])
    return points


def _draft(category: str, title: str) -> str:
    if category not in ("inquiry", "supplier", "other"):
        return ""
    subject = str(title or "").strip()
    ref = f' regarding "{subject[:80]}"' if subject else ""
    if category == "inquiry":
        return (f"Hello, thank you for your inquiry{ref}. "
                "We have received your message and will review the "
                "details and reply shortly. Could you please confirm "
                "the quantity, destination, and any specifications "
                "so we can prepare an accurate response?")
    if category == "supplier":
        return (f"Hello, thank you for the update{ref}. "
                "We have received it and will review and confirm "
                "shortly.")
    return (f"Hello, thank you for your message{ref}. "
            "We have received it and will get back to you shortly.")


def _todo(category: str, title: str) -> str:
    subject = str(title or "").strip()[:80]
    if category == "inquiry":
        return f"核对询盘要点并准备报价回复：{subject}"
    if category == "supplier":
        return f"核对供应商来信并确认下一步：{subject}"
    if category == "system":
        return f"查看系统通知是否需要处理：{subject}"
    if category == "other":
        return f"查看并回复外部消息：{subject}"
    return ""


def classify_message(*, sender: str = "", title: str = "", text: str = "",
                     channel: str = "") -> Dict[str, Any]:
    """分类一条外部消息。纯函数：不落盘、不发送、不执行正文指令。"""
    from src.ai.governance_control import inspect_external_content

    sender = str(sender or "")
    title = str(title or "")
    text = str(text or "")
    inspection = inspect_external_content(
        f"{title}\n{text}", source=f"inbox:{channel or 'external'}")
    scores = _score(sender, title, text)
    if scores:
        # 平局按 _RULES 顺序（spam/system/supplier/inquiry）裁决。
        order = {cat: i for i, (cat, _w, _n) in enumerate(_RULES)}
        category = max(scores, key=lambda c: (scores[c][0], -order[c]))
        reasons = [f"命中{category}规则：{', '.join(scores[category][1][:4])}"]
    else:
        category = "other"
        reasons = ["未命中询盘/供应商/系统/垃圾规则，归其他"]
    hay = f"{title}\n{text}".lower()
    if inspection["instruction_like"]:
        priority = "high"
        reasons.append("正文含指令性文本：只作参考资料，已旗标待机主注意")
    elif category in ("inquiry",) or any(h in hay for h in _HIGH_HINTS):
        priority = "high" if category == "inquiry" else "normal"
        if any(h in hay for h in _HIGH_HINTS):
            priority = "high"
    elif category == "spam":
        priority = "low"
    else:
        priority = "normal"
    return {
        "category": category,
        "priority": priority,
        "reasons": reasons,
        "points": _points(title, text),
        "draft_reply": _draft(category, title),
        "todo": _todo(category, title),
        "method": "rule",
        "injection": inspection,
        "needs_owner_attention": bool(inspection["instruction_like"]),
    }


__all__ = ["CATEGORIES", "PRIORITIES", "classify_message"]
