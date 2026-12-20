"""严格 MAJOR.MINOR.PATCH semver 唯一权威单出口（委托 packaging）。

自研面清查分片 A（2026-12-19）真替换 ``upgrade/release_record``
手写 ``_SEMVER`` 正则解析。版本解析/规范化归
``packaging.version.Version``（Apache-2.0 OR BSD-2-Clause，
锁 26.3、已直接声明、oss-registry used:yes，src 版本比较
既有唯一权威）；本模块只做产品契约外壳：

- 契约仍是严格三段、无前导零、无 epoch/pre/post/dev/local。
  packaging 裸用会放行并规范化 ``01.2.3``/``v1.2.3``/``1.2``/
  ``1.2.3rc1``，故以规范形等值门收紧：``str(Version(text))``
  必须与原文逐字相等且 release 恰三段，门外一律
  :class:`SemverError` fail-closed，绝不猜测修补。
- 首尾空白按旧契约 strip 后判定。
"""

from __future__ import annotations

__all__ = ["SemverError", "parse_semver", "target_is_legacy"]


class SemverError(ValueError):
    """严格 semver 非法（fail-closed）。"""


def parse_semver(text: str) -> tuple[int, int, int]:
    """解析严格 ``MAJOR.MINOR.PATCH`` 为三元组；非法抛 SemverError。"""
    from packaging.version import InvalidVersion, Version

    if not isinstance(text, str):
        raise SemverError(f"not MAJOR.MINOR.PATCH semver: {text!r}")
    stripped = text.strip()
    try:
        version = Version(stripped)
    except InvalidVersion as exc:
        raise SemverError(f"not MAJOR.MINOR.PATCH semver: {text!r}") from exc
    if (
        str(version) != stripped
        or len(version.release) != 3
        or version.epoch
        or version.pre is not None
        or version.post is not None
        or version.dev is not None
        or version.local is not None
    ):
        raise SemverError(f"not MAJOR.MINOR.PATCH semver: {text!r}")
    major, minor, patch = version.release
    return major, minor, patch


def target_is_legacy(target_version, min_build: str) -> bool:
    """回滚目标版本是否早于 min_build 唯一判定（backend-five23）。

    此前 upgrade.compat / upgrade.keyformat 各写一份（仅最低
    版本常量不同，由调用方绑定）：版本未知或无法解析一律按
    「可能读不懂旧数据」保守判 True，宁可多降级一次。
    """
    if not target_version:
        return True
    from packaging.version import InvalidVersion, Version

    # nosemgrep: jarvis-swallow-exception-return-success
    try:
        return Version(str(target_version)) < Version(min_build)
    except InvalidVersion:
        return True
