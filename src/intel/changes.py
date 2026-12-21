"""版本变更检测适配层：判定唯一权威在 TS 核心，本模块只做形状转换。

比较基线必须是**最近一次可比快照**（排除抓取失败、没有版本也没有提交的行）。
这样一次断网不会把「v1.0.0」误判成「变成 None」，也不会产生假变更。

变更记录必须写清「从哪版到哪版、什么时候发现」；首次抓取不算变更。

判定（首次抓取/抓取失败不可比较/旧快照 tag 兼容/发布失败只比 commit/
changed 理由文案）已真移植到 ``sidecar/src/version-change.ts``（Paperclip
MIT validator 判定形式，目录级许可核见 sidecar/NOTICE.md），Python 判定
已删除（7488 例差分对拍旧判定 0 不一致）。本模块保留 dataclass 形状与
既有函数签名，经 ``src/dual_engine/version_change.py`` 调 TS 核心；
GitHub 抓取、快照/变更落盘与报告组装仍是 Python 单一真相。核心不可用时
fail-closed 抛错：绝不编造变更结论、绝不本地猜快照比较。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.intel.models import ChangeRecord


@dataclass(frozen=True)
class ChangeDecision:
    changed: bool
    first_capture: bool
    previous_version: str | None
    current_version: str | None
    previous_commit: str | None
    current_commit: str | None
    reason: str

    def history(self, detected_at: str | None = None) -> dict[str, Any]:
        """给 ``osi_provenance.change_history`` 用的结构化说明。"""
        if self.first_capture:
            return {"first_capture": True}
        payload: dict[str, Any] = {
            "changed": self.changed,
            "previous_version": self.previous_version,
            "current_version": self.current_version,
            "previous_commit": self.previous_commit,
            "current_commit": self.current_commit,
            "reason": self.reason,
        }
        if self.changed and detected_at:
            payload["detected_at"] = detected_at
        return payload

    def to_record(
        self,
        repo_url: str,
        *,
        source_url: str,
        detected_at: str,
        source: str = "github",
    ) -> ChangeRecord | None:
        if not self.changed:
            return None
        return ChangeRecord(
            repo_url=repo_url,
            source=source,
            source_url=source_url,
            previous_version=self.previous_version,
            current_version=self.current_version,
            previous_commit=self.previous_commit,
            current_commit=self.current_commit,
            detected_at=detected_at,
            note=self.reason,
        )


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.version_change import default_client

    return default_client()


def _space(space_id: Any) -> str:
    from src.dual_engine.version_change import envelope_space_id

    return envelope_space_id(space_id)


def detect_change(
    previous: dict[str, Any] | None,
    current_version: str | None,
    current_commit: str | None,
    *,
    current_available: bool,
    client: Any = None,
    space_id: Any = None,
) -> ChangeDecision:
    """比较最近一次快照与本次抓取结果（判定在 TS 核心）。

    * ``previous is None`` → 首次抓取，不是变更；
    * 本次抓取失败或没有版本/提交 → 不可比较，不产生变更；
    * 版本或提交任一不同 → 有变化，必须记一条。
    """
    result = _client(client).call(
        "detect",
        _space(space_id),
        {
            "previous": previous,
            "current_version": current_version,
            "current_commit": current_commit,
            "current_available": current_available,
        },
    )
    payload = result["decision"]
    return ChangeDecision(
        changed=bool(payload["changed"]),
        first_capture=bool(payload["first_capture"]),
        previous_version=payload["previous_version"],
        current_version=payload["current_version"],
        previous_commit=payload["previous_commit"],
        current_commit=payload["current_commit"],
        reason=str(payload["reason"]),
    )


__all__ = ["ChangeDecision", "detect_change"]
