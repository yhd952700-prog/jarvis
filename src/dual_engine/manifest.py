"""双引擎版本清单校验：Python / Node / sidecar 版本锁定与升级回滚门。

清单本体在 ``packaging/dual-engine-manifest.json``（安装清单，只加清单
不改安装器逻辑）；本模块是其唯一校验器。规则：
- 三引擎版本必须精确钉死（x.y.z），范围/浮动（^ ~ >= * latest）拒绝。
- Python 须落在 pyproject ``>=3.12,<3.13``；随包 Node 钉版须
  >=24.24.0,<25（四家 TS 核心下限取严：Rakazo ^24.24、
  OpenClaw >=24.16<25、Paperclip >=24.11）。开发机现版可低于钉版
  （本机 v24.22.1 差距登记在 manifest node.local_gap），但清单
  钉版目标不许低于 24.24.0，payload 构建校验实装恰为钉版。
- 升级顺序固定：停 sidecar → 升 Python → 升 sidecar → 健康门；
  健康门失败必须回滚到上一清单版本，顺序/回滚/健康门缺一拒绝。
- 权威声明必须与 gate.AUTHORITY_DECLARATION 一致（Python 账本唯一
  真相、sidecar 无状态），清单不得另立第二真相。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

from packaging.version import Version

try:
    from src.dual_engine.gate import AUTHORITY_DECLARATION
except ImportError:  # pragma: no cover
    from .gate import AUTHORITY_DECLARATION  # type: ignore

SCHEMA_VERSION = 1
UPGRADE_ORDER = ("stop_sidecar", "upgrade_python", "upgrade_sidecar", "health_gate")
_PINNED_RE = re.compile(r"^\d+\.\d+\.\d+$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
#: 随包 Node 官方哈希登记的必备键（Windows payload 校验面）。
REQUIRED_NODE_SHA256_KEYS = ("win-x64/node.exe",)


def _pinned_version(v: Any) -> Version | None:
    """x.y.z 钉版门不变；解析/比较委托 packaging.Version（唯一版本权威）。"""
    if not isinstance(v, str) or not _PINNED_RE.match(v.strip()):
        return None
    return Version(v.strip())


def validate_manifest(manifest: Any) -> list[str]:
    """返回错误列表，空=合格。任何结构不确定都算错误（fail-closed）。"""
    errors: list[str] = []
    if not isinstance(manifest, Mapping):
        return ["manifest must be an object"]
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")

    python = manifest.get("python") or {}
    pv = _pinned_version(python.get("version"))
    if pv is None:
        errors.append("python.version must be pinned x.y.z")
    elif not (Version("3.12.0") <= pv < Version("3.13.0")):
        errors.append("python.version must satisfy >=3.12,<3.13")

    node = manifest.get("node") or {}
    nv = _pinned_version(node.get("version"))
    if nv is None:
        errors.append("node.version must be pinned x.y.z")
    elif not (Version("24.24.0") <= nv < Version("25.0.0")):
        errors.append("node.version must satisfy >=24.24.0,<25 "
                      "(Rakazo ^24.24 floor)")
    if not str(node.get("license") or "").strip():
        errors.append("node.license is required (SBOM registration)")
    # 官方 SHA256 登记 fail-closed：随包 node.exe 本体不入库，构建
    # 暂存与装后自检凭此哈希认版；缺失/畸形/键名与钉版不一致即拒。
    sha256 = node.get("official_sha256")
    if not isinstance(sha256, Mapping) or not sha256:
        errors.append("node.official_sha256 registration is required")
    else:
        for key in REQUIRED_NODE_SHA256_KEYS:
            if key not in sha256:
                errors.append(f"node.official_sha256 missing {key!r}")
        for key, value in sha256.items():
            if not isinstance(value, str) or not _SHA256_RE.match(value):
                errors.append(
                    f"node.official_sha256[{key!r}] must be 64-hex sha256")
            if nv is not None and "node-v" in str(key) and \
                    f"node-v{nv.release[0]}.{nv.release[1]}.{nv.release[2]}-" not in str(key):
                errors.append(
                    f"node.official_sha256 key {key!r} does not match "
                    f"pinned node version")
    shasums_url = str(node.get("shasums_url") or "")
    if nv is not None and shasums_url != (
            f"https://nodejs.org/dist/v{nv.release[0]}.{nv.release[1]}.{nv.release[2]}/"
            "SHASUMS256.txt"):
        errors.append("node.shasums_url must be the official "
                      "SHASUMS256.txt for the pinned version")

    sidecar = manifest.get("sidecar") or {}
    if not str(sidecar.get("name") or "").strip():
        errors.append("sidecar.name is required")
    if _pinned_version(sidecar.get("version")) is None:
        errors.append("sidecar.version must be pinned x.y.z")
    if not str(sidecar.get("entry") or "").strip():
        errors.append("sidecar.entry is required")

    upgrade = manifest.get("upgrade") or {}
    if tuple(upgrade.get("order") or ()) != UPGRADE_ORDER:
        errors.append(f"upgrade.order must be {list(UPGRADE_ORDER)}")
    rollback = upgrade.get("rollback") or {}
    if rollback.get("on_health_gate_failure") != "restore_previous_manifest":
        errors.append("upgrade.rollback.on_health_gate_failure must be "
                      "restore_previous_manifest")
    if not str(rollback.get("previous_manifest") or "").strip():
        errors.append("upgrade.rollback.previous_manifest is required")
    health = upgrade.get("health_gate") or {}
    checks = health.get("checks")
    if not isinstance(checks, list) or not checks or not all(
            isinstance(c, str) and c.strip() for c in checks):
        errors.append("upgrade.health_gate.checks must be a non-empty list")
    timeout = health.get("timeout_seconds")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) \
            or timeout <= 0:
        errors.append("upgrade.health_gate.timeout_seconds must be > 0")

    authority = manifest.get("authority") or {}
    for key in ("ledger_owner", "approval_owner", "sidecar_role",
                "sidecar_may_write_db", "sidecar_may_write_ledger",
                "second_truth_forbidden", "credentials"):
        if authority.get(key) != AUTHORITY_DECLARATION[key]:
            errors.append(f"authority.{key} must be "
                          f"{AUTHORITY_DECLARATION[key]!r}")

    sbom = manifest.get("sbom") or {}
    if not str(sbom.get("registration") or "").strip():
        errors.append("sbom.registration path is required")
    return errors


def compatibility_warnings(manifest: Mapping[str, Any]) -> list[str]:
    """兼容警告：钉版已满足 Rakazo ^24.24 时为空。

    validate_manifest 已把 <24.24 的钉版判为错误；本函数保留给
    旧清单/开发机现版的诊断口径，不再是放行通道。"""
    warnings: list[str] = []
    nv = _pinned_version((manifest.get("node") or {}).get("version"))
    if nv is not None and nv < Version("24.24.0"):
        warnings.append(
            "node <24.24: Rakazo computer core requires ^24.24; "
            "upgrade Node before enabling it")
    return warnings


def load_manifest(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object")
    return data


def assert_valid_manifest(path: str | Path) -> dict[str, Any]:
    manifest = load_manifest(path)
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("dual-engine manifest invalid: " + "; ".join(errors))
    return manifest


def upgrade_plan(manifest: Mapping[str, Any]) -> list[str]:
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("dual-engine manifest invalid: " + "; ".join(errors))
    return list(UPGRADE_ORDER)
