"""集成建议适配层：判定唯一权威在 TS 核心，本模块只做形状转换。

策略只有三种：``采用`` / ``改造`` / ``仅借鉴设计``。
许可证不可采用或未识别的候选，``adoptable`` 必为 ``False``，不得进入
「建议采用」列表。

判定（不可采用必仅借鉴、缺失/假实现→采用、半成品→改造、无缺口→仅借鉴、
effort/risk/summary 文案）已真移植到 ``sidecar/src/intel-proposal.ts``
（Paperclip MIT validator 判定形式，目录级许可核见 sidecar/NOTICE.md），
Python 判定已删除（2867 例差分对拍旧判定 0 不一致）。本模块保留
dataclass 形状与既有函数签名，经 ``src/dual_engine/intel_proposal.py``
调 TS 核心；GitHub 抓取、缺口分析、建议落盘与报告组装仍是 Python
单一真相。核心不可用时 fail-closed 抛错：绝不编造建议、绝不本地猜
adoptable。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from src.common.store_value import (
    exact_text,
    judged_bool,
    judged_indices,
    long_text,
)
from src.intel.licenses import LicenseDecision
from src.intel.models import Candidate, ProposalRecord

DISCLAIMER = "由 AI 生成，未经人工复核"


@dataclass
class GapFindingLike:
    """鸭子类型：只需 ``capability`` 与 ``status`` 两个字段。"""

    capability: str
    status: str


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.intel_proposal import default_client

    return default_client()


def _space(space_id: Any) -> str:
    from src.dual_engine.intel_proposal import envelope_space_id

    return envelope_space_id(space_id)


def build_proposal(
    candidate: Candidate,
    decision: LicenseDecision,
    findings: Sequence[GapFindingLike],
    created_at: str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> ProposalRecord:
    """根据许可证结论与能力缺口生成一条可持久化的建议（判定在 TS 核心）。"""
    result = _client(client).call(
        "build",
        _space(space_id),
        {
            "candidate": {
                "name": candidate.name,
                "repo_url": candidate.repo_url,
            },
            "decision": {
                "allowed": decision.allowed,
                "requires_note": decision.requires_note,
                "license_id": decision.license_id,
                "verdict": decision.verdict.value,
                "category": decision.category.value,
                "reason": decision.reason,
            },
            "findings": [
                {"status": finding.status} for finding in findings
            ],
            "created_at": created_at,
        },
    )
    payload = result.get("proposal") if type(result) is dict else None
    if type(payload) is not dict:
        raise ValueError("proposal verdict shape is invalid")
    return ProposalRecord(
        repo_url=exact_text(payload.get("repo_url"), max_len=2048),
        strategy=exact_text(payload.get("strategy")),
        effort=exact_text(payload.get("effort")),
        risk=exact_text(payload.get("risk")),
        license_conclusion=exact_text(payload.get("license_conclusion")),
        adoptable=judged_bool(payload.get("adoptable")),
        summary=long_text(payload.get("summary")),
        created_at=exact_text(payload.get("created_at")),
        disclaimer=long_text(payload.get("disclaimer")),
    )


def list_adoptable(
    proposals: Sequence[ProposalRecord],
    *,
    client: Any = None,
    space_id: Any = None,
) -> list[ProposalRecord]:
    result = _client(client).call(
        "adoptable",
        _space(space_id),
        {"adoptable": [proposal.adoptable for proposal in proposals]},
    )
    indices = result.get("indices") if type(result) is dict else None
    return [proposals[index]
            for index in judged_indices(indices, len(proposals))]
