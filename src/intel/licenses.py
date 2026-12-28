"""许可证判定适配层：判定唯一权威在 TS 核心，本模块只做形状转换。

三分类（使用落点）：

* ``runtime`` —— 必须宽松；黑名单（GPL / AGPL / SSPL / BUSL / CC-BY-NC）
  一律拒绝。
* ``build``  —— 可放宽；copyleft 可用于独立构建工具，但必须注明约束。
* ``tool``   —— 独立进程调用；LGPL 类可接受，但必须注明动态链接/修改义务。

任何 ``unknown`` 一律拒绝进入「建议采用」列表。

判定（LICENSE 原文检测顺序、黑名单、非 OSI 集、三落点规则、理由文案）
已真移植到 ``sidecar/src/license-assessment.ts``（Paperclip MIT
validator 判定形式，目录级许可核见 sidecar/NOTICE.md），Python 判定
已删除（717 例差分对拍旧判定 0 不一致）。本模块保留 dataclass 形状与
既有函数签名，经 ``src/dual_engine/license_assessment.py`` 调 TS 核心；
GitHub 抓取、候选/建议组装与落盘仍是 Python 单一真相。核心不可用时
fail-closed 抛错：绝不编造 allowed、绝不靠仓库标签猜许可证。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.common.store_value import exact_text, judged_bool, long_text
from src.intel.models import LicenseCategory, LicenseVerdict


@dataclass(frozen=True)
class LicenseAssessment:
    """一段 LICENSE 原文的判定结果。"""

    license_id: str
    verdict: LicenseVerdict
    raw_sha256: str
    matched_evidence: str


@dataclass(frozen=True)
class LicenseDecision:
    """结合使用落点后的采用结论。"""

    allowed: bool
    category: LicenseCategory
    reason: str
    requires_note: bool
    license_id: str
    verdict: LicenseVerdict


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.license_assessment import default_client

    return default_client()


def _space(space_id: Any) -> str:
    from src.dual_engine.license_assessment import envelope_space_id

    return envelope_space_id(space_id)


def _assessment(payload: dict[str, Any]) -> LicenseAssessment:
    if type(payload) is not dict:
        raise ValueError("license verdict shape is invalid")
    return LicenseAssessment(
        license_id=exact_text(payload.get("license_id")),
        verdict=LicenseVerdict(exact_text(payload.get("verdict"))),
        raw_sha256=exact_text(payload.get("raw_sha256"), allow_empty=True),
        matched_evidence=long_text(payload.get("matched_evidence")),
    )


def _decision(payload: dict[str, Any]) -> LicenseDecision:
    if type(payload) is not dict:
        raise ValueError("license verdict shape is invalid")
    return LicenseDecision(
        allowed=judged_bool(payload.get("allowed")),
        category=LicenseCategory(exact_text(payload.get("category"))),
        reason=long_text(payload.get("reason")),
        requires_note=judged_bool(payload.get("requires_note")),
        license_id=exact_text(payload.get("license_id")),
        verdict=LicenseVerdict(exact_text(payload.get("verdict"))),
    )


def _call(client: Any, method: str, space_id: Any, params: dict[str, Any]) -> Any:
    from src.dual_engine.license_assessment import (
        LicenseAssessmentRefusalError,
    )

    try:
        return _client(client).call(method, _space(space_id), params)
    except LicenseAssessmentRefusalError as exc:
        if exc.reason == "invalid_category":
            # Preserve the old Python surface: LicenseCategory(value)
            # raised ValueError for an unknown category spelling.
            raise ValueError(str(exc)) from exc
        raise


def _category_value(category: LicenseCategory | str) -> str:
    return category.value if isinstance(category, LicenseCategory) else str(category)


def assess_license_text(
    text: str, *, client: Any = None, space_id: Any = None
) -> LicenseAssessment:
    """判定 LICENSE 原文，并返回原文 SHA-256 作为可追溯证据。"""
    result = _call(client, "assess", space_id, {"text": text or ""})
    return _assessment(result["assessment"])


def decide_for_category(
    assessment: LicenseAssessment,
    category: LicenseCategory | str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> LicenseDecision:
    """把许可证判定落到具体使用场景，返回是否可进入「建议采用」。"""
    result = _call(
        client,
        "decide",
        space_id,
        {
            "assessment": {
                "license_id": assessment.license_id,
                "verdict": assessment.verdict.value,
            },
            "category": _category_value(category),
        },
    )
    return _decision(result["decision"])


def assess_and_decide(
    text: str,
    category: LicenseCategory | str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> tuple[LicenseAssessment, LicenseDecision]:
    """一次 IPC 完成判定 + 落点结论（scanner 热路径用）。"""
    result = _call(
        client,
        "assess_and_decide",
        space_id,
        {"text": text or "", "category": _category_value(category)},
    )
    return _assessment(result["assessment"]), _decision(result["decision"])


def unknown_assessment(
    reason: str, *, client: Any = None, space_id: Any = None
) -> LicenseAssessment:
    """未获取 LICENSE 原文时的显式 unknown 判定（不伪造许可证标签）。"""
    result = _call(client, "unknown", space_id, {"reason": reason})
    return _assessment(result["assessment"])


def unknown_and_decide(
    reason: str,
    category: LicenseCategory | str,
    *,
    client: Any = None,
    space_id: Any = None,
) -> tuple[LicenseAssessment, LicenseDecision]:
    """未获取原文时一次 IPC 完成 unknown 判定 + 落点结论。"""
    result = _call(
        client,
        "unknown_and_decide",
        space_id,
        {"reason": reason, "category": _category_value(category)},
    )
    return _assessment(result["assessment"]), _decision(result["decision"])
