"""双引擎随包面完整性门：payload / 安装树 / 升级包输入的单一校验。

第九批 C：此前 stage_payload 在组装时以 official_sha256 哈希门认版，
但组装之后的每一道门都只验存在——smoke_payload 核心门完全不看
双引擎、verify_payload_clean 与 make_release 只查五件在位。payload
在冒烟/清理/打包之间被损坏或顶替（node.exe 换件、manifest 改哈希
配对、LICENSE 假冒、sidecar 测试文件泄漏、runtime-node 多余二进制
随包）都能静默通过本地全链，只有手动触发的 windows CI artifact
核查验哈希。本模块是组装后各门共用的唯一校验：

* manifest payload 五件齐全（sidecar 入口 + node.exe + LICENSE +
  dual-engine-manifest + DUAL-ENGINE-SBOM）；
* payload manifest / SBOM 与仓库源文件逐字节一致（源在位时）——
  改 manifest 哈希再配对换 exe 的双件顶替在此中止；
* node.exe SHA256 == manifest 登记的官方 win-x64 哈希；
* LICENSE 为官方 Node.js LICENSE 形态；
* SBOM 登记 status == bundled；
* sidecar/package.json 身份（name/private/type/scripts.start/
  engines 精确/零 npm 依赖）与 manifest 对账；
* sidecar 随包形态白名单 .ts/.json/.md/.nvmrc、无 *.test.ts 泄漏、
  无符号链接；runtime-node 恰为 node.exe + LICENSE 两件。

只读校验，不写树。返回问题列表，空 = 合格（fail-closed：任何
解析不确定都算问题）。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent

PAYLOAD_FILES = (
    "sidecar/src/server.ts",
    "runtime-node/node.exe",
    "runtime-node/LICENSE",
    "packaging/dual-engine-manifest.json",
    "compliance/DUAL-ENGINE-SBOM.json",
)

_LICENSE_MARKERS = (
    "Node.js is licensed for use as follows:",
    "Copyright Node.js contributors",
)

_DEP_FIELDS = (
    "dependencies", "devDependencies", "peerDependencies",
    "optionalDependencies", "bundledDependencies",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_json(path: Path, problems: List[str], label: str) -> Optional[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problems.append(f"{label} 无法解析：{exc}")
        return None
    if not isinstance(data, dict):
        problems.append(f"{label} 必须是 JSON 对象")
        return None
    return data


def check_dual_engine_payload(
    app_root: Path, *, source_root: Optional[Path] = None,
) -> List[str]:
    """校验组装后的双引擎随包面；返回问题列表，空 = 合格。

    ``source_root`` 为仓库根（默认本模块所在仓库）：payload 内的
    manifest / SBOM 必须与源文件逐字节一致。源文件不在位时跳过
    同源核对（独立安装树自检），其余门照常。
    """
    app_root = Path(app_root)
    problems: List[str] = []
    for rel in PAYLOAD_FILES:
        if not (app_root / rel).is_file():
            problems.append(f"缺少双引擎随包文件 {rel}")
    if problems:
        return problems

    source_root = REPO_ROOT if source_root is None else Path(source_root)
    for rel in ("packaging/dual-engine-manifest.json",
                "compliance/DUAL-ENGINE-SBOM.json"):
        source = source_root / rel
        if source.is_file() and \
                (app_root / rel).read_bytes() != source.read_bytes():
            problems.append(f"随包 {rel} 与仓库源文件字节不一致")

    manifest = _load_json(
        app_root / "packaging/dual-engine-manifest.json",
        problems, "packaging/dual-engine-manifest.json")
    registration = _load_json(
        app_root / "compliance/DUAL-ENGINE-SBOM.json",
        problems, "compliance/DUAL-ENGINE-SBOM.json")
    package = _load_json(
        app_root / "sidecar/package.json", problems, "sidecar/package.json")
    if manifest is None:
        return problems
    if registration is not None and registration.get("status") != "bundled":
        problems.append(
            "compliance/DUAL-ENGINE-SBOM.json status 不是 bundled")
    if (manifest.get("bundling") or {}).get("status") != "bundled":
        problems.append("dual-engine-manifest bundling.status 不是 bundled")

    node = manifest.get("node") or {}
    expected = (node.get("official_sha256") or {}).get("win-x64/node.exe")
    actual = _sha256(app_root / "runtime-node/node.exe")
    if not expected or actual != expected:
        problems.append(
            f"runtime-node/node.exe SHA256 {actual} != 官方登记 {expected}")

    license_head = (app_root / "runtime-node/LICENSE").read_bytes()[:4096] \
        .decode("utf-8", errors="replace")
    if any(marker not in license_head for marker in _LICENSE_MARKERS):
        problems.append(
            "runtime-node/LICENSE 不是官方 Node.js LICENSE 形态")

    runtime_files = sorted(
        path.relative_to(app_root / "runtime-node").as_posix()
        for path in (app_root / "runtime-node").rglob("*") if path.is_file())
    if runtime_files != ["LICENSE", "node.exe"]:
        problems.append(
            f"runtime-node 随包集应恰为 node.exe + LICENSE，实为 "
            f"{runtime_files}")

    sidecar = manifest.get("sidecar") or {}
    if package is not None:
        if package.get("name") != sidecar.get("name"):
            problems.append(
                f"sidecar 包名漂移：{package.get('name')!r} != "
                f"{sidecar.get('name')!r}")
        if package.get("private") is not True:
            problems.append("sidecar package.json private 必须为 true")
        if package.get("type") != "module":
            problems.append("sidecar package.json type 必须为 module")
        if (package.get("scripts") or {}).get("start") != \
                "node src/server.ts":
            problems.append(
                "sidecar scripts.start 必须为 'node src/server.ts'")
        if package.get("version") != sidecar.get("version"):
            problems.append(
                f"sidecar 版本漂移：{package.get('version')} != "
                f"{sidecar.get('version')}")
        engines = str((package.get("engines") or {}).get("node") or "")
        if engines != node.get("engines"):
            problems.append(
                f"sidecar engines.node {engines!r} != manifest "
                f"{node.get('engines')!r}")
        for field in _DEP_FIELDS:
            if package.get(field):
                problems.append(
                    f"sidecar 出现未登记 npm {field}："
                    f"{sorted(package[field])}")

    for path in (app_root / "sidecar").rglob("*"):
        rel = path.relative_to(app_root).as_posix()
        if path.is_symlink():
            problems.append(f"sidecar 随包含符号链接 {rel}")
        elif path.is_file():
            if path.name.endswith(".test.ts"):
                problems.append(f"sidecar 测试文件误入随包面 {rel}")
            elif path.name != ".nvmrc" and \
                    path.suffix not in (".ts", ".json", ".md"):
                problems.append(f"sidecar 随包含非白名单形态文件 {rel}")
    return problems
