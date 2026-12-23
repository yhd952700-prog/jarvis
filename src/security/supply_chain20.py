"""安全20供应链面薄切片（2026-12-23）：漏洞扫描/依赖供应链检查。

口径（140cov-C S12/S13）：Trivy/OSV-Scanner/Syft/Grype均为Apache-2.0
开发/CI期外部工具，不随产品运行时打包、不联网；本层只解析其报告与
锁文件/SBOM做发布门判定，解析失败fail-closed。零新依赖。
"""
from __future__ import annotations

import re
from typing import Any

_SEVERITIES = ("critical", "high", "medium", "low", "unknown")


def _norm_severity(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in ("critical",):
        return "critical"
    if text in ("high",):
        return "high"
    if text in ("medium", "moderate"):
        return "medium"
    if text in ("low",):
        return "low"
    return "unknown"


def parse_vuln_report(report: Any, *, source: str) -> dict[str, Any]:
    """S12：OSV-Scanner JSON报告归一化+发布门（critical/high即fail）。"""
    counts = {s: 0 for s in _SEVERITIES}
    if source != "osv" or not isinstance(report, dict) \
            or not isinstance(report.get("results"), list):
        return {"gate": "fail", "reason": "unparseable_report",
                "counts": counts, "total": 0, "findings": []}
    findings: list[dict[str, Any]] = []
    for result in report["results"]:
        if not isinstance(result, dict):
            continue
        for pkg in result.get("packages") or []:
            if not isinstance(pkg, dict):
                continue
            name = ((pkg.get("package") or {}).get("name")
                    if isinstance(pkg.get("package"), dict) else None)
            for vuln in pkg.get("vulnerabilities") or []:
                if not isinstance(vuln, dict):
                    continue
                severity = _norm_severity(
                    vuln.get("severity")
                    or (vuln.get("database_specific") or {}).get("severity")
                    if isinstance(vuln.get("database_specific"), dict)
                    else vuln.get("severity"))
                counts[severity] += 1
                findings.append({"id": vuln.get("id"), "package": name,
                                 "severity": severity,
                                 "fixed": vuln.get("fixed")})
    gate = "fail" if counts["critical"] or counts["high"] else "pass"
    return {"gate": gate, "counts": counts, "total": len(findings),
            "findings": findings}


_PINNED = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;\\]+)")


def audit_lockfile(text: Any) -> dict[str, Any]:
    """S13：requirements锁文件审计——须钉版本+哈希，未钉逐条点名。"""
    pinned = 0
    unpinned: list[str] = []
    missing_hash: list[str] = []
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = _PINNED.match(line)
        if match:
            pinned += 1
            if "--hash=sha256:" not in line:
                missing_hash.append(match.group(1))
        else:
            name = re.split(r"[<>=!~\[\s;]", line, maxsplit=1)[0]
            if name:
                unpinned.append(name)
    return {"pinned": pinned, "unpinned": unpinned,
            "missing_hash": missing_hash,
            "ok": not unpinned and not missing_hash}


def sbom_check(sbom: Any) -> dict[str, Any]:
    """S13：CycloneDX SBOM完整性——组件计数+许可证缺失点名。"""
    if not isinstance(sbom, dict) or sbom.get("bomFormat") != "CycloneDX" \
            or not isinstance(sbom.get("components"), list):
        return {"ok": False, "reason": "unparseable_sbom", "components": 0,
                "missing_license": []}
    missing: list[str] = []
    for comp in sbom["components"]:
        if not isinstance(comp, dict):
            continue
        licenses = comp.get("licenses")
        if not isinstance(licenses, list) or not licenses:
            missing.append(str(comp.get("name") or "unknown"))
    return {"ok": not missing, "components": len(sbom["components"]),
            "missing_license": missing}
