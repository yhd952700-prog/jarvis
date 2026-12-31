"""更新通道：稳定（stable）与测试（testing）。

制度（Hughes 2026-12-18 升级制度任务书）：查版必须分通道。判定
唯一权威是双引擎 TS 核心 ``sidecar/src/update-channel.ts``
（IPC ``update.channel``，global_legacy 桶）；本模块只是适配层，
不再保留 Python 判定副本——清单解析、版本选择、配置校验共用
同一口径：

* ``stable`` 通道只看标为 stable 且**不是预发布版**（rc/alpha/
  beta/dev 等）的发布项——清单把预发布版误标 stable 也不会发
  给稳定用户；
* ``testing`` 通道看全部发布项（stable + testing）；
* 旧清单没有 ``channel`` 字段时按版本号推断：预发布版归
  testing，正式版归 stable（向后兼容已发布的清单）；
* 通道名只认 ``stable`` / ``testing``，写错直接拒绝，不静默
  当 stable。

核心不可用时调用抛错 fail-closed，绝不回落本地判定编造通道；
清单 URL、签名、路径与凭证不进 IPC，只有通道值、版本串与显式
channel 原值进。
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

CHANNEL_STABLE = "stable"
CHANNEL_TESTING = "testing"
CHANNELS = (CHANNEL_STABLE, CHANNEL_TESTING)
DEFAULT_CHANNEL = CHANNEL_STABLE

CHANNEL_TEXT = {
    CHANNEL_STABLE: "稳定通道",
    CHANNEL_TESTING: "测试通道",
}


def _encode(value: Any) -> dict[str, Any]:
    """Typed-fact extraction only; semantics are the TS core's."""
    if value is None:
        return {"kind": "none"}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, int):
        return {"kind": "int", "text": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "text": repr(value)}
    if isinstance(value, str):
        return {"kind": "str", "value": value}
    return {"kind": "other", "text": str(value), "repr": repr(value)}


def _call(method: str, params: dict[str, Any]) -> Any:
    from src.dual_engine import update_channel as contract

    try:
        return contract.default_client().call(
            method, contract.GLOBAL_SPACE, params)
    except contract.UpdateChannelRefusalError as exc:
        if exc.reason == "update_channel_invalid":
            raise ValueError(str(exc)) from exc
        raise


def normalize_channel(value: Any, *, context: str = "更新通道") -> str:
    """校验并规范化通道名；非法值抛 ``ValueError``（调用方转成自己的错误）。"""
    result = _call("normalize", {"value": _encode(value), "context": context})
    return str(result["channel"])


def is_prerelease(version: str) -> bool:
    result = _call("is_prerelease", {"version_text": str(version)})
    return result["is_prerelease"] is True


def infer_channel(version: str, explicit: Any = None) -> str:
    """清单项的通道：显式字段优先（须合法），缺失时按预发布与否推断。"""
    result = _call("infer", {
        "version_text": str(version),
        "explicit": None if explicit is None else _encode(explicit),
    })
    return str(result["channel"])


def eligible_releases(releases: Iterable[Any], channel: str) -> list[Any]:
    items = list(releases)
    if not items:
        # Old semantics: an empty list never validates the channel.
        return []
    result = _call("eligible", {
        "channel": _encode(channel),
        "items": [
            {
                "channel": (
                    None
                    if (raw := getattr(item, "channel", None)) is None
                    else _encode(raw)
                ),
                "version_text": (
                    version if isinstance(
                        version := getattr(item, "version", ""), str) else ""
                ),
            }
            for item in items
        ],
    })
    verdicts = result["eligible"]
    return [item for item, ok in zip(items, verdicts, strict=True) if ok is True]


def release_eligible(release: Any, channel: str) -> bool:
    """该发布项在指定通道是否可见。"""
    return bool(eligible_releases([release], channel))
