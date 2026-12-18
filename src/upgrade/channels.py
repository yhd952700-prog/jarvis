"""更新通道：稳定（stable）与测试（testing）。

制度（Hughes 2026-12-18 升级制度任务书）：查版必须分通道。规则写死在这里，
清单解析、版本选择、配置校验共用同一口径，避免各处各判一套：

* ``stable`` 通道只看标为 stable 且**不是预发布版**（rc/alpha/beta/dev 等）
  的发布项——清单把预发布版误标 stable 也不会发给稳定用户；
* ``testing`` 通道看全部发布项（stable + testing），取最高版本；
* 旧清单没有 ``channel`` 字段时按版本号推断：预发布版归 testing，
  正式版归 stable（向后兼容已发布的清单）；
* 通道名只认 ``stable`` / ``testing``，写错直接拒绝，不静默当 stable。
"""

from __future__ import annotations

from typing import Any, Iterable, List

from packaging.version import InvalidVersion, Version

CHANNEL_STABLE = "stable"
CHANNEL_TESTING = "testing"
CHANNELS = (CHANNEL_STABLE, CHANNEL_TESTING)
DEFAULT_CHANNEL = CHANNEL_STABLE

CHANNEL_TEXT = {
    CHANNEL_STABLE: "稳定通道",
    CHANNEL_TESTING: "测试通道",
}


def normalize_channel(value: Any, *, context: str = "更新通道") -> str:
    """校验并规范化通道名；非法值抛 ``ValueError``（调用方转成自己的错误）。"""
    if value is None or (isinstance(value, str) and not value.strip()):
        return DEFAULT_CHANNEL
    channel = str(value).strip().lower()
    if channel not in CHANNELS:
        raise ValueError(
            f"{context}无效：{value!r}（只支持 stable / testing）"
        )
    return channel


def is_prerelease(version: str) -> bool:
    try:
        return Version(str(version).strip()).is_prerelease
    except InvalidVersion:
        return False


def infer_channel(version: str, explicit: Any = None) -> str:
    """清单项的通道：显式字段优先（须合法），缺失时按预发布与否推断。"""
    if explicit is not None and str(explicit).strip():
        return normalize_channel(explicit, context="发布清单 channel")
    return CHANNEL_TESTING if is_prerelease(version) else CHANNEL_STABLE


def release_eligible(release: Any, channel: str) -> bool:
    """该发布项在指定通道是否可见。"""
    channel = normalize_channel(channel)
    if channel == CHANNEL_TESTING:
        return True
    release_channel = getattr(release, "channel", None) or infer_channel(
        getattr(release, "version", "")
    )
    if release_channel != CHANNEL_STABLE:
        return False
    # 双保险：误标 stable 的预发布版绝不进稳定通道。
    return not is_prerelease(getattr(release, "version", ""))


def eligible_releases(releases: Iterable[Any], channel: str) -> List[Any]:
    return [item for item in releases if release_eligible(item, channel)]
