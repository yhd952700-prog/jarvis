"""安全20供应链面薄切片（2026-12-23）：漏洞扫描/依赖供应链检查。

口径（140cov-C S12/S13）：Trivy/OSV-Scanner/Syft/Grype均为Apache-2.0
开发/CI期外部工具，不随产品运行时打包、不联网；本层只解析其报告与
锁文件/SBOM做发布门判定，解析失败fail-closed。零新依赖。
形状判定唯一权威 src/common/sbom_value.py（sbom-check 20261227）。
"""
from __future__ import annotations

from typing import Any

from src.common.sbom_value import (
    judged_lockfile, judged_sbom, judged_vuln_report)


def parse_vuln_report(report: Any, *, source: str) -> dict[str, Any]:
    """S12：OSV-Scanner JSON报告归一化+发布门（critical/high即fail）。"""
    return judged_vuln_report(report, source=source)


def audit_lockfile(text: Any) -> dict[str, Any]:
    """S13：requirements锁文件审计——须钉版本+哈希，未钉逐条点名。"""
    return judged_lockfile(text)


def sbom_check(sbom: Any) -> dict[str, Any]:
    """S13：CycloneDX SBOM完整性——组件计数+许可证缺失点名。"""
    return judged_sbom(sbom)
