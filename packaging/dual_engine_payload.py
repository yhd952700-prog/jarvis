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
* sidecar 随包集恰为源非测试全集且逐文件字节一致（源在位时，
  第十批 C）——此前只验形态，payload 删改非入口 TS 核心
  （budget-policy 等）smoke/verify/make_release 全放行；
* node.exe SHA256 == manifest 登记的官方 win-x64 哈希；
* LICENSE 全文哈希 == manifest 登记的官方 license_sha256
  （CRLF 归一化等价，第十一批 C：形态门拦不住截断/改尾）；
* manifest 本体过 src.dual_engine.manifest 唯一校验器
  （第十一批 C：源与 payload 同漂移时版本下限/键集此前无门），
  SBOM components 重名不 last-wins 藏漂移；
* SBOM 登记 status == bundled，且 node/sidecar/cpython 组件的
  版本与官方哈希与 manifest 对账（源登记漂移不随包）；
* sidecar/package.json 身份（name/private/type/scripts.start/
  engines 精确/零 npm 依赖）与 manifest 对账；
* sidecar 随包形态白名单 .ts/.json/.md/.nvmrc、无 *.test.ts 泄漏、
  无符号链接；runtime-node 恰为 node.exe + LICENSE 两件、无符号链接。
  畸形结构（section/scripts/engines 非对象等）一律记问题不裸抛。

只读校验，不写树。返回问题列表，空 = 合格（fail-closed：任何
解析不确定都算问题）。
"""

from __future__ import annotations

import hashlib
import json
import sys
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


def license_sha256_normalized(data: bytes) -> str:
    """官方 LICENSE 全文哈希（CRLF 归一化等价，第十一批 C）。

    登记值取自 SHASUMS256 已核的官方发行 LICENSE（LF）；win zip
    内 LICENSE 字节形态未验，行尾 CRLF/LF 差异不作冒充通道，
    截断/改文归一化后仍不符。stage_payload 与本门共用此一实现。
    """
    return hashlib.sha256(
        data.replace(b"\r\n", b"\n")).hexdigest()


def _validate_manifest_registration(
        manifest: dict, candidates, problems: list) -> None:
    """manifest 本体过唯一校验器（第十一批 C）。

    此前组装门只核 status 与 SBOM 对账：源与 payload 同漂移
    （钉版跌破下限、登记键增删、哈希键集漂移）时字节同源仍
    成立，本地全链无门。校验器在源根/安装根/本模块仓库根
    任一在位处取；不在位或导入失败即记问题（fail-closed）。
    """
    for root in candidates:
        root = Path(root)
        if (root / "src" / "dual_engine" / "manifest.py").is_file():
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            break
    else:
        problems.append(
            "dual-engine manifest 校验器不在位"
            "（src/dual_engine/manifest.py），无法复核登记")
        return
    try:
        from src.dual_engine.manifest import validate_manifest
        errors = validate_manifest(manifest)
    except Exception as exc:  # noqa: BLE001 - fail-closed 登记
        problems.append(f"dual-engine manifest 校验器执行失败：{exc}")
        return
    for error in errors:
        problems.append(f"dual-engine manifest 登记不合规：{error}")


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


def _section(data: dict, key: str, problems: List[str],
             label: str) -> dict:
    value = data.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        problems.append(f"{label}.{key} 必须是 JSON 对象")
        return {}
    return value


def _sidecar_relset(root: Path) -> set:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and not path.name.endswith(".test.ts")
        and "node_modules" not in path.relative_to(root).parts
    }


def check_dual_engine_payload(
    app_root: Path, *, source_root: Optional[Path] = None,
    source_manifest: Optional[Path] = None,
    source_sbom: Optional[Path] = None,
    source_sidecar: Optional[Path] = None,
) -> List[str]:
    """校验组装后的双引擎随包面；返回问题列表，空 = 合格。

    ``source_root`` 为仓库根（默认本模块所在仓库）：payload 内的
    manifest / SBOM / sidecar 全集必须与源逐字节一致。源不在位时
    跳过同源核对（独立安装树自检），其余门照常。stage_payload
    复制后复核时显式传源三件（其清单路径可被构建参数覆盖）。
    """
    app_root = Path(app_root)
    problems: List[str] = []
    for rel in PAYLOAD_FILES:
        if not (app_root / rel).is_file():
            problems.append(f"缺少双引擎随包文件 {rel}")
    if problems:
        return problems

    source_root = REPO_ROOT if source_root is None else Path(source_root)
    identity_sources = (
        ("packaging/dual-engine-manifest.json",
         source_manifest or source_root
         / "packaging/dual-engine-manifest.json"),
        ("compliance/DUAL-ENGINE-SBOM.json",
         source_sbom or source_root / "compliance/DUAL-ENGINE-SBOM.json"),
    )
    for rel, source in identity_sources:
        source = Path(source)
        if source.is_file() and \
                (app_root / rel).read_bytes() != source.read_bytes():
            problems.append(f"随包 {rel} 与仓库源文件字节不一致")

    # sidecar 整集 + 内容同源（第十批 C）：形态白名单拦不住删改
    # 非入口核心——缺 budget-policy.ts 的 payload 此前冒烟/卫生/
    # 升级包三门全过，装完才在 fail-closed 路径上爆。源在位时
    # 随包集必须恰为源非测试全集且逐文件字节一致（与 stage
    # 组装门、windows CI 整集比对同口径，本地链中间亦有门）。
    sidecar_source = Path(source_sidecar) if source_sidecar \
        else source_root / "sidecar"
    if sidecar_source.is_dir():
        expected = _sidecar_relset(sidecar_source)
        staged = _sidecar_relset(app_root / "sidecar")
        if staged != expected:
            problems.append(
                "sidecar 随包集与源非测试全集不一致："
                f"缺失 {sorted(expected - staged)}，"
                f"多余 {sorted(staged - expected)}")
        for rel in sorted(expected & staged):
            if (app_root / "sidecar" / rel).read_bytes() != \
                    (sidecar_source / rel).read_bytes():
                problems.append(f"随包 sidecar/{rel} 与源文件字节不一致")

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
    _validate_manifest_registration(
        manifest, (source_root, app_root, REPO_ROOT), problems)
    bundling = _section(manifest, "bundling", problems,
                        "dual-engine-manifest")
    node = _section(manifest, "node", problems, "dual-engine-manifest")
    sidecar = _section(manifest, "sidecar", problems,
                       "dual-engine-manifest")
    python_reg = _section(manifest, "python", problems,
                          "dual-engine-manifest")
    if bundling.get("status") != "bundled":
        problems.append("dual-engine-manifest bundling.status 不是 bundled")
    if registration is not None:
        if registration.get("status") != "bundled":
            problems.append(
                "compliance/DUAL-ENGINE-SBOM.json status 不是 bundled")
        # SBOM 登记与 manifest 对账（第十批 C）：此前只靠测试核对，
        # 源登记的 pin/哈希漂移可随包出门、总 SBOM 随之错版。
        if registration.get("formal_package_built") != \
                bundling.get("formal_package_built"):
            problems.append(
                "DUAL-ENGINE-SBOM formal_package_built 与 manifest "
                "bundling 登记不一致")
        components = registration.get("components")
        if not isinstance(components, list):
            problems.append("DUAL-ENGINE-SBOM components 必须是数组")
            components = []
        # 重名组件不 last-wins（第十一批 C）：同名两件时后件
        # 此前覆盖前件，漂移的那件可藏在登记里随包。
        names = [entry.get("name") for entry in components
                 if isinstance(entry, dict)]
        duplicates = sorted({name for name in names
                             if names.count(name) > 1},
                            key=lambda name: str(name))
        if duplicates:
            problems.append(
                f"DUAL-ENGINE-SBOM components 重名 {duplicates}")
        by_name = {
            entry.get("name"): entry for entry in components
            if isinstance(entry, dict)}
        node_reg = by_name.get("node") or {}
        if node_reg.get("version") != node.get("version") or \
                node_reg.get("official_sha256") != \
                node.get("official_sha256") or \
                node_reg.get("license_sha256") != \
                node.get("license_sha256"):
            problems.append(
                "DUAL-ENGINE-SBOM node 组件版本/官方哈希与 manifest "
                "登记不一致")
        sidecar_reg = by_name.get(sidecar.get("name")) or {}
        if sidecar_reg.get("version") != sidecar.get("version"):
            problems.append(
                "DUAL-ENGINE-SBOM sidecar 组件版本与 manifest 登记不一致")
        cpython_reg = by_name.get("cpython") or {}
        if cpython_reg.get("version") != python_reg.get("version"):
            problems.append(
                "DUAL-ENGINE-SBOM cpython 组件版本与 manifest 登记不一致")

    official = node.get("official_sha256")
    expected = official.get("win-x64/node.exe") \
        if isinstance(official, dict) else None
    actual = _sha256(app_root / "runtime-node/node.exe")
    if not expected or actual != expected:
        problems.append(
            f"runtime-node/node.exe SHA256 {actual} != 官方登记 {expected}")

    license_bytes = (app_root / "runtime-node/LICENSE").read_bytes()
    license_head = license_bytes[:4096].decode(
        "utf-8", errors="replace")
    if any(marker not in license_head for marker in _LICENSE_MARKERS):
        problems.append(
            "runtime-node/LICENSE 不是官方 Node.js LICENSE 形态")
    # 全文哈希门（第十一批 C）：形态门只看头 4KB，截断/改尾的
    # 假全文此前随包；归一化哈希须恰为 manifest 登记值。
    license_actual = license_sha256_normalized(license_bytes)
    if license_actual != node.get("license_sha256"):
        problems.append(
            f"runtime-node/LICENSE SHA256（CRLF 归一化）"
            f"{license_actual} != 官方登记 "
            f"{node.get('license_sha256')}")

    runtime_files = sorted(
        path.relative_to(app_root / "runtime-node").as_posix()
        for path in (app_root / "runtime-node").rglob("*") if path.is_file())
    if runtime_files != ["LICENSE", "node.exe"]:
        problems.append(
            f"runtime-node 随包集应恰为 node.exe + LICENSE，实为 "
            f"{runtime_files}")
    for path in (app_root / "runtime-node").rglob("*"):
        if path.is_symlink():
            problems.append(
                "runtime-node 随包含符号链接 "
                f"{path.relative_to(app_root).as_posix()}")

    if package is not None:
        if package.get("name") != sidecar.get("name"):
            problems.append(
                f"sidecar 包名漂移：{package.get('name')!r} != "
                f"{sidecar.get('name')!r}")
        if package.get("private") is not True:
            problems.append("sidecar package.json private 必须为 true")
        if package.get("type") != "module":
            problems.append("sidecar package.json type 必须为 module")
        scripts = _section(package, "scripts", problems,
                           "sidecar/package.json")
        if scripts.get("start") != "node src/server.ts":
            problems.append(
                "sidecar scripts.start 必须为 'node src/server.ts'")
        if package.get("version") != sidecar.get("version"):
            problems.append(
                f"sidecar 版本漂移：{package.get('version')} != "
                f"{sidecar.get('version')}")
        engines = str(_section(package, "engines", problems,
                               "sidecar/package.json").get("node") or "")
        if engines != node.get("engines"):
            problems.append(
                f"sidecar engines.node {engines!r} != manifest "
                f"{node.get('engines')!r}")
        for field in _DEP_FIELDS:
            deps = package.get(field)
            if deps:
                names = sorted(deps) if isinstance(deps, dict) \
                    else [repr(deps)]
                problems.append(
                    f"sidecar 出现未登记 npm {field}：{names}")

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
