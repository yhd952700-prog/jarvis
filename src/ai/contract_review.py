"""合同审查辅助一期（九能力审计 2026-12-21，组1裁定）。

路线：CUAD 41 类条款分类体系（CC-BY-4.0，归因保留）抽常用类作
审查清单骨架 + 透明规则命中 + 证据 span（原文摘录/偏移/sha256，
无证据不标结论，复用 evidence_chain 口径）。Docling 结构解析为
E POC 待外部运行批准，本期纯文本。LexNLP AGPL 拒绝、ContractNLI
许可冲突 H。输出为审查辅助、非法律意见，高风险提示律师复核。
"""
from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List

DISCLAIMER = "审查辅助，非法律意见；高风险条款请专业律师复核。"
# CUAD 类别子集（CC-BY-4.0, The Atticus Project）-> 中英命中词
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
HIGH_RISK = {"Uncapped Liability", "Non-Compete", "Exclusivity",
             "Termination For Convenience", "IP Ownership Assignment"}


class ContractError(ValueError):
    pass


def review_contract(*, text: str, title: str = "") -> Dict[str, Any]:
    body = str(text or "")
    if len(body.strip()) < 20:
        raise ContractError("合同文本过短，无法审查")
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    lower = body.lower()
    findings: List[Dict[str, Any]] = []
    for category, needles in CHECKLIST.items():
        for needle in needles:
            idx = lower.find(needle.lower())
            if idx < 0:
                continue
            start = max(0, idx - 60)
            excerpt = body[start:idx + len(needle) + 60].replace("\n", " ")
            findings.append({
                "category": category,
                "risk": "high" if category in HIGH_RISK else "review",
                "evidence": {"excerpt": excerpt, "offset": idx,
                             "document_sha256": digest},
            })
            break
    found = {f["category"] for f in findings}
    missing = [c for c in CHECKLIST if c not in found]
    return {"title": str(title or "")[:120],
            "document_sha256": digest,
            "checklist_source": "CUAD subset (CC-BY-4.0, Atticus Project)",
            "engine": "rule-checklist-v1",
            "findings": findings,
            "not_found_categories": missing,
            "high_risk_count": sum(1 for f in findings
                                   if f["risk"] == "high"),
            "disclaimer": DISCLAIMER}
