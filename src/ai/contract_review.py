"""合同审查辅助一期（九能力审计 2026-12-21，组1裁定）。

路线：CUAD 41 类条款分类体系（CC-BY-4.0，归因保留）抽常用类作
审查清单骨架 + 透明规则命中 + 证据 span（原文摘录/偏移/sha256，
无证据不标结论，复用 evidence_chain 口径）。Docling 结构解析为
E POC 待外部运行批准，本期纯文本。LexNLP AGPL 拒绝、ContractNLI
许可冲突 H。输出为审查辅助、非法律意见，高风险提示律师复核。

判定唯一权威是 TS core
sidecar/src/contract-review-judgement.ts（IPC
contract.review，dual-engine 306批A）：文本过短门、12 类清单
逐类首命中针选取、证据窗偏移、高风险分档、未命中类与高风险
计数、标题截断长，旧序不变。本模块只按旧序探针 typed facts
（strip 后长度、逐针命中偏移与针长、标题长度）并本地回填
合同原文摘录与 sha256，合同/标题原文不进 IPC，核心不可用
fail-closed。
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict

DISCLAIMER = "审查辅助，非法律意见；高风险条款请专业律师复核。"
# CUAD 类别子集（CC-BY-4.0, The Atticus Project）-> 中英命中词。
# 针表是 Python 探针表（原文搜索不进 IPC）；类别序/高风险分档/
# 首命中选取判定在 TS core。
CHECKLIST = {
    "Governing Law": ("governing law", "适用法律", "管辖法律"),
    "Termination For Convenience": ("terminate for convenience",
                                    "任意解除", "单方解除"),
    "Renewal Term": ("auto-renew", "automatic renewal", "自动续约"),
    "Non-Compete": ("non-compete", "noncompete", "竞业禁止", "竞业限制"),
    "Exclusivity": ("exclusive", "exclusivity", "独家", "排他"),
    "Uncapped Liability": ("unlimited liability", "uncapped",
                           "无限责任", "责任不设上限"),
    "Liquidated Damages": ("liquidated damages", "违约金"),
    "IP Ownership Assignment": ("assigns all intellectual property",
                                "知识产权归", "全部知识产权"),
    "Confidentiality": ("confidential", "保密"),
    "Payment Terms": ("payment within", "net 30", "付款期限", "账期"),
    "Warranty Duration": ("warranty period", "质保期", "保修期"),
    "Arbitration": ("arbitration", "仲裁"),
}


class ContractError(ValueError):
    pass


def _judge(phase: str, params: dict) -> dict:
    from src.dual_engine import contract_review_judgement as contract

    return contract.judge(
        "contract_review", contract.GLOBAL_SPACE,
        {"phase": phase, **params})


def review_contract(*, text: str, title: str = "") -> Dict[str, Any]:
    from src.common.contract_value import (
        label_or_none, review_gate_action_or_none, review_text_or_none,
        review_verdict_or_none,
    )

    body = review_text_or_none(text)
    if body is None:
        raise ContractError("合同文本非法，无法审查")
    title_label = label_or_none(title)
    if title_label is None:
        raise ContractError("合同标题非法，无法审查")
    stripped_len = len(body.strip())
    gate = _judge("gate", {"stripped_len": stripped_len})
    action = review_gate_action_or_none(gate, stripped_len)
    if action is None:
        raise ContractError(
            "合同审查判定核心返回了无法识别的裁定，已按安全口径拒绝。")
    if action == "raise_short":
        raise ContractError("合同文本过短，无法审查")
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    lower = body.lower()
    categories = []
    for needles in CHECKLIST.values():
        categories.append({
            "hits": [lower.find(needle.lower()) for needle in needles],
            "needle_lens": [len(needle) for needle in needles],
        })
    title_text = title_label
    raw_verdict = _judge("review", {
        "title_len": len(title_text),
        "categories": categories,
    })
    verdict = review_verdict_or_none(
        raw_verdict, category_names=list(CHECKLIST),
        categories=categories, title_len=len(title_text))
    if verdict is None:
        raise ContractError(
            "合同审查判定核心返回了无法识别的裁定，已按安全口径拒绝。")
    findings = []
    for finding in verdict["findings"]:
        excerpt = body[finding["excerpt_start"]:finding["excerpt_end"]] \
            .replace("\n", " ")
        findings.append({
            "category": finding["category"],
            "risk": finding["risk"],
            "evidence": {"excerpt": excerpt,
                         "offset": finding["offset"],
                         "document_sha256": digest},
        })
    return {"title": title_text[:verdict["title_len"]],
            "document_sha256": digest,
            "checklist_source": "CUAD subset (CC-BY-4.0, Atticus Project)",
            "engine": "rule-checklist-v1",
            "findings": findings,
            "not_found_categories": verdict["not_found_categories"],
            "high_risk_count": verdict["high_risk_count"],
            "disclaimer": DISCLAIMER}
