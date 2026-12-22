#!/usr/bin/env python3
"""一键可重现打包（Linux 交叉验证入口，Phase 3 repro 线）。

一条命令，从干净克隆跑到产物清单::

    python packaging/build_release.py
    python packaging/build_release.py --verify-repro   # 同一干净树连续两次构建并逐项比对
    python packaging/build_release.py --out dist/repro --keep

产物（``--out`` 下，默认 ``dist/repro``，已被 .gitignore 忽略）::

    manifest.json            产物清单（文件列表 + sha256）
    run-a/                   第一次构建
      app/                   Linux 探测安装树（见下）
      release/               jarvis-<版本>-upgrade.zip + JARVIS_RELEASE.json
                             + dev-path-report.txt
      probe-manifest.json    探测组装说明 + 工具链版本 + 时间钉
      nsis/                  makensis 交叉编译产物（签名前 exe）
    run-b/                   （仅 --verify-repro）第二次构建，同结构
    repro-report.json        （仅 --verify-repro）逐项差异表

诚实边界（Linux 探测树 ≠ Windows 安装树）
----------------------------------------
* stage_payload 的 Windows 部分（离线 CPython 运行时、win32 依赖、A1–A13
  剪枝守卫、运行时自检、合规门禁）无法在 Linux 跑，探测树不含 ``runtime/``
  代码，也不伪造这些文件。合规两文件分两路：THIRD-PARTY-NOTICES.txt 由
  真实生成器按构建 venv 的 dist-info 现算（docs/compliance/ 的已签入快照
  是旧模板，不含现行品牌 lockup，过不了 brand_guard）；sbom-cyclonedx.json
  取 docs/compliance/ 的生成物原样入树（E26：由 scripts/generate_sbom.py
  用 cyclonedx-bom 从 requirements.txt 真生成；sbom_audit 只认 Windows payload）。
  两路来源都如实记进 probe-manifest。
* 因此本入口验证的是 **升级包构建（make_release）+ NSIS 交叉编译
  （makensis）的可重现性**，不是 Windows 安装器的可安装性。真安装器仍须
  在 Windows 构建机用 ``packaging/build_windows_installer.ps1`` 出。
* NSIS 步骤用 fixture 树（探测树 + ``runtime/python.exe`` 与
  ``runtime/pythonw.exe`` 空桩），只验证 makensis 字节确定性，不验证安装
  功能；NSI 的装后核对块（REQUIRED-FILES-CHECK）只查文件在位，空桩满足在位性。
* 签名不在可重现验证内：osslsigncode 签名依赖外网 TSA，签名时间写进 PE，
  签名后 exe 本就不可字节重现；验证以签名前 exe 为准（见 repro-report）。
* 签名步骤（E10）：``--sign-installer``（或 ``JARVIS_SIGN_INSTALLER=1``）时，
  NSIS 编译后立即用 ``packaging/installer_signing.py`` 签名并验签，产物为
  同目录 ``*-signed.exe`` 旁挂文件 + probe-manifest ``signing`` 段记录；
  证书/私钥缺失、工具缺失、签名或验签失败一律在写 manifest 前停（无签/
  签坏即停，绝不降级未签名继续）。证书经 ``JARVIS_SIGN_CERT`` /
  ``JARVIS_SIGN_KEY`` / ``JARVIS_SIGN_TSA`` 注入（默认自签证书，真签只换
  环境变量）。未启用时流水线行为与此前逐字一致。

时间钉
------
默认 ``released_at`` = HEAD 提交时间（干净树才可跑；脏树须 --allow-dirty），
即同一提交的两次构建默认就钉死同一时间，不用手工传。``--released-at`` 或
环境变量 ``SOURCE_DATE_EPOCH`` 可覆盖。钉死范围：包内 marker、console 签章
built_at、console-build.json built_at、外层清单 generated_at、
dev-path-report 生成时间、ZIP 条目时间（FIXED_ZIP_TIME 1980-01-01）。

makensis 临时文件规则（0.8.0 六连败教训）：makensis 用 tmpfile() 在 /tmp
中转数据，TMPDIR 不被认；/tmp 是 512M tmpfs，写满即 SIGBUS。本脚本编前
核 /tmp 余量：fixture 超过余量一半即显性失败（先清配额 / 换 tmpfs 方案，
见 packaging/toolchain.py::MAKENSIS_TMP_RULE），不静默等 SIGBUS。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGING_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PACKAGING_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGING_DIR))

import toolchain  # noqa: E402
import console_provenance  # noqa: E402
import installer_signing  # noqa: E402  签名+校验步骤（E10，失败即停）

#: NSI 装后核对块要求的必备文件（与 src/desktop/diagnostics.py 的
#: _INSTALL_REQUIRED_ENTRIES、tests/test_installer_required_files.py 一致）。
NSIS_REQUIRED_FILES: Tuple[str, ...] = (
    "src/__init__.py",
    "src/gateway/__init__.py",
    "src/desktop/__init__.py",
    "config/logging.yaml",
    "Jarvis.bat",
    "runtime/python.exe",
    "runtime/pythonw.exe",
    "scripts/jarvis_desktop.py",
    "ui2-workbench/index.html",
    "START-HERE.txt",
)


def _log(message: str = "") -> None:
    print(message, flush=True)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_for_dir(root: Path) -> List[Dict[str, Any]]:
    """目录的产物清单：相对路径 + 字节数 + sha256（排序保证稳定）。"""
    items: List[Dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        items.append({
            "path": path.relative_to(root).as_posix(),
            "size": path.stat().st_size,
            "sha256": _sha256_file(path),
        })
    items.sort(key=lambda item: item["path"])
    return items


def _child_env() -> Tuple[Dict[str, str], Dict[str, str]]:
    """构建子进程的环境：只移除误报的运行时注入变量，其余原样透传。

    ``JARVIS_USER_TIMEZONE=America/Tijuana`` 是运行时注入的用户时区，
    打包链没有任何代码读它；但 env_guard 会把含 ``/`` 的值当相对路径解析，
    从仓库根跑时 ``America/Tijuana`` 正好落在仓库内而误报。只移除这一项，
    且如实记进 probe-manifest；其他 JARVIS_* 变量仍由 env_guard 全量核查，
    真指向仓库/临时目录的一律显性失败。
    """
    env = dict(os.environ)
    removed: Dict[str, str] = {}
    if "JARVIS_USER_TIMEZONE" in env:
        removed["JARVIS_USER_TIMEZONE"] = (
            f"{env.pop('JARVIS_USER_TIMEZONE')}（运行时注入的用户时区；"
            "env_guard 误读为相对路径，打包链无代码读它，故子进程环境中移除）"
        )
    return env, removed


def _run(cmd: List[str], *, cwd: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
    _log(f"  $ {' '.join(cmd)}")
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, env=env,
        text=True, encoding="utf-8", errors="replace",
    )


def _git(args: List[str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(REPO_ROOT),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 失败：{proc.stderr.strip()}")
    return proc.stdout.strip()


def _git_head() -> Tuple[str, str]:
    out = _git(["log", "-1", "--format=%H %cI"])
    sha, _, committed = out.partition(" ")
    return sha, committed


def _git_clean() -> bool:
    return _git(["status", "--porcelain"]) == ""


def _load_stage_payload():
    spec = importlib.util.spec_from_file_location(
        "stage_payload_for_repro", PACKAGING_DIR / "stage_payload.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses 解析类型时要查 sys.modules
    spec.loader.exec_module(module)
    return module


def _project_version() -> str:
    source = (REPO_ROOT / "src" / "version.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', source, re.M)
    if not match:
        raise SystemExit("src/version.py 中找不到 APP_VERSION（版本号唯一真源缺失）")
    return match.group(1)


def _dist_has_license_text(dist_info: Path) -> bool:
    """dist-info 是否带随包许可证文本（与 third_party_notices._license_files 同口径）。"""
    pattern = re.compile(r"^(licen[cs]e|copying|notice)", re.IGNORECASE)
    licenses_dir = dist_info / "licenses"
    if licenses_dir.is_dir() and any(p.is_file() for p in licenses_dir.rglob("*")):
        return True
    return any(p.is_file() and pattern.match(p.name) for p in dist_info.iterdir())


def _dist_name_version(dist_info: Path) -> Tuple[str, str]:
    metadata = dist_info / "METADATA"
    name, version = dist_info.name.split("-")[0], "?"
    try:
        for line in metadata.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Name: "):
                name = line[len("Name: "):].strip()
            elif line.startswith("Version: "):
                version = line[len("Version: "):].strip()
    except OSError:
        pass
    return name, version


def _generate_probe_notices(app_dir: Path, stage: Any) -> Dict[str, Any]:
    """用真实生成器给探测树现算 THIRD-PARTY-NOTICES.txt。

    输入是构建解释器 venv（当前即 venv-v6）的 ``*.dist-info`` 元数据——
    不是 Windows payload 实装。只纳入带随包许可证文本的发行包（生成器硬门禁，
    缺文本即中止）；另按 stage_payload.DIST_INFO_LICENSE_SOURCES 补齐 3 个
    已知缺文本包（与 Windows 路同一份上游 LICENSE 文本）。无文本的 venv
    附加包排除并记录。产物只进探测树与升级包（可重现验证用），绝不可随真
    安装包分发——真包的声明须由 Windows 路按 payload 实装现算。
    """
    import sysconfig
    import third_party_notices  # noqa: PLC0415  同目录脚本模块

    venv_site = Path(sysconfig.get_path("purelib"))
    site_packages = app_dir / "runtime" / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    included: List[str] = []
    seeded: List[str] = []
    excluded: List[str] = []
    for dist_info in sorted(venv_site.iterdir()):
        if not dist_info.is_dir() or not dist_info.name.endswith(".dist-info"):
            continue
        name, version = _dist_name_version(dist_info)
        target = site_packages / dist_info.name
        if name.lower() in stage.DIST_INFO_LICENSE_SOURCES:
            shutil.copytree(dist_info, target)
            file_name, _url = stage.DIST_INFO_LICENSE_SOURCES[name.lower()]
            dest = target / "licenses" / file_name
            if not dest.is_file():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(stage.LICENSES_DIR / file_name, dest)
            seeded.append(f"{name} {version}")
            continue
        if _dist_has_license_text(dist_info):
            shutil.copytree(dist_info, target)
            included.append(f"{name} {version}")
        else:
            excluded.append(f"{name} {version}")
    third_party_notices.write(app_dir)
    _log(f"      声明生成 -> THIRD-PARTY-NOTICES.txt（{len(included) + len(seeded)} 个发行包，"
         f"其中补文本 {len(seeded)} 个；排除无文本 {len(excluded)} 个）")
    return {
        "source": f"构建解释器 venv 的 *.dist-info 元数据（{venv_site}），非 Windows payload 实装",
        "dist_count": len(included) + len(seeded),
        "seeded": seeded,
        "excluded_no_license_text": excluded,
        "included": sorted(included + seeded),
    }


def _stage_linux_app_tree(app_dir: Path, *, version: str, released_at: str) -> Dict[str, Any]:
    """组装 Linux 探测安装树：复用 stage_payload 的复制逻辑，只跳过 Windows 部分。

    返回 probe-manifest 的 ``app_tree`` 段（组装说明，供审计）。
    跳过的 Windows 部分与原因见 probe-manifest，不伪造、不静默。
    """
    stage = _load_stage_payload()
    from src.upgrade.console_contract import (  # noqa: E402
        CONTRACT_RELPATH,
        FRONTEND_CONTRACT_RELPATH,
        build_stamp,
        console_files_under,
        read_backend_contract_from_source,
        ui2_files_under,
    )

    _log("[3/6] 组装 Linux 探测安装树（复用 stage_payload 复制逻辑，跳过 Windows 部分）")
    if app_dir.exists():
        shutil.rmtree(app_dir)
    app_dir.mkdir(parents=True)

    # [2/5] 源码与配置（与 stage_payload.build 相同）。
    for name in stage.SOURCE_DIRS:
        count = stage._copy_tree(REPO_ROOT / name, app_dir / name,
                                 extra_ignore=stage.SOURCE_TEST_EXCLUDES)
        _log(f"      {name:8s} -> {count} 个文件")
    count = stage._copy_config(REPO_ROOT / "config", app_dir / "config")
    _log(f"      config   -> {count} 个文件（已剔除凭据/私钥/容器配置）")
    for name in stage.ROOT_FILES:
        shutil.copy2(REPO_ROOT / name, app_dir / name)
    for name in stage.ROOT_METADATA_FILES:
        source = REPO_ROOT / name
        if source.is_file():
            shutil.copy2(source, app_dir / name)

    # [3/5] 控制台：正典 dist 原样复制 + 来源记录（built_at 钉到 released_at，
    # 否则 console-build.json 原样进包会让包字节随时间漂移）+ 契约签章。
    console_src = stage.CANONICAL_CONSOLE_DIST
    console_count = stage._copy_tree(console_src, app_dir / "console")
    ui2_count = stage.copy_ui2_workbench(app_dir)
    _log(f"      ui2-workbench -> {ui2_count} 个文件（/ui2 同源挂载）")
    # 双引擎 sidecar 源码随探测树；钉版 Node win 运行时是 Windows-only，
    # Linux 探测如实记跳过（copy_sidecar require_node_runtime=False）。
    sidecar_info = stage.copy_sidecar(app_dir, require_node_runtime=False)
    _log(f"      sidecar -> {sidecar_info['sidecar_files']} 个文件"
         f"（Node {sidecar_info['node_pinned']} 运行时 {sidecar_info['node_runtime']}）")
    _log(f"      console  -> {console_count} 个文件（来源 {console_src}，正典 dist）")
    meta = console_provenance.write_canonical_dist_metadata(
        app_dir / "console",
        canonical_dir=stage.CANONICAL_CONSOLE_DIST,
        version=version,
        built_at=released_at,
    )
    _log(f"      console 来源记录 -> canonical-dist，正典指纹 {meta['source_sha256'][:12]}…")
    backend_contract = read_backend_contract_from_source(
        (app_dir / "src" / "gateway" / "contract.py").read_text(encoding="utf-8")
    )
    def _tree_files(tree: str) -> Dict[str, bytes]:
        return {
            path.relative_to(app_dir).as_posix(): path.read_bytes()
            for path in (app_dir / tree).rglob("*")
            if path.is_file()
        }

    console_stamp = build_stamp(
        console_files_under(_tree_files("console")),
        backend_contract=backend_contract,
        version=version, built_at=released_at,
        ui2_files=ui2_files_under(_tree_files("ui2-workbench")),
    )
    stamp_text = json.dumps(console_stamp, ensure_ascii=False, indent=2) + "\n"
    (app_dir / FRONTEND_CONTRACT_RELPATH).write_text(stamp_text, encoding="utf-8")
    (app_dir / CONTRACT_RELPATH).write_text(stamp_text, encoding="utf-8")
    _log(
        f"      前端契约签章 -> api_contract={console_stamp['api_contract']}，"
        f"console 指纹 {console_stamp['console_fingerprint'][:12]}…，"
        f"ui2 指纹 {console_stamp['ui2_fingerprint'][:12]}…"
    )
    script_count = stage._copy_scripts(app_dir)
    _log(f"      scripts  -> {script_count} 个文件")

    # 合规材料（Linux 探测口径，见模块 docstring 与 probe-manifest）：
    # - licenses/：原样复制 packaging/licenses（19 个文件）。
    # - THIRD-PARTY-NOTICES.txt：用真实生成器现算，但输入是构建 venv 的
    #   *.dist-info 元数据，不是 Windows payload 实装——docs/compliance/ 的
    #   已签入快照是旧模板（"Jarvis AI OS · ..."），不含现行品牌 lockup，
    #   过不了 brand_guard，故不能原样入树。只纳入带随包许可证文本的发行包
    #   （生成器硬门禁），另按 DIST_INFO_LICENSE_SOURCES 补齐 3 个已知缺文本包。
    # - sbom-cyclonedx.json：取 docs/compliance/ 已签入的生成物原样入树
    #   （E26：该文件现由 scripts/generate_sbom.py 用 cyclonedx-bom 从
    #   requirements.txt 真生成，不再是 2026-11-10 的旧快照；sbom_audit
    #   只认 Windows payload 的 runtime/，Linux 上无法现算；生成物过
    #   brand_guard 的禁词扫描，无 lockup 要求）。
    stage._copy_tree(stage.LICENSES_DIR, app_dir / "licenses")
    notices_info = _generate_probe_notices(app_dir, stage)
    shutil.copy2(REPO_ROOT / "docs" / "compliance" / "sbom-cyclonedx.json",
                 app_dir / "sbom-cyclonedx.json")
    _log(f"      合规材料 -> THIRD-PARTY-NOTICES.txt（现算，{notices_info['dist_count']} 个发行包；"
         f"排除无文本 {len(notices_info['excluded_no_license_text'])} 个）"
         " / sbom-cyclonedx.json（generate_sbom.py 真生成物） / licenses")

    # [5/5] 入口脚本与清单（与 stage_payload.build 相同）。
    stage._write_start_bat(app_dir)
    stage._write_start_here(app_dir, version)
    stage.write_build_info(app_dir, version)
    license_count = stage._copy_product_license(app_dir)
    icon_ok = stage._write_ico(stage.APP_ICON_ICO, app_dir / "assets" / "jarvis.ico")
    _log(
        "      入口     -> Jarvis.bat / START-HERE.txt"
        f"{' / assets/jarvis.ico' if icon_ok else ''}"
        f"{' / LICENSE' if license_count else ' / LICENSE（缺，见 stage_payload 警告）'}"
    )
    stage._assert_payload_hygiene(app_dir)
    stage._assert_brand_guard(app_dir)
    dev_hits = stage._audit_dev_paths(app_dir)
    blocking = [
        hit for hit in dev_hits
        if "Jarvis-AI-OS" in hit and not hit.startswith("src/")
    ]
    if blocking:
        raise SystemExit("安装树夹带了开发机仓库路径（打包缺陷）：\n  " + "\n  ".join(blocking))
    _log(f"      开发路径审计：{len(dev_hits)} 处（均为布局探测/注释，见 probe-manifest）")
    _log("      凭据检查 -> 未发现 auth_secrets / human_identities / servers.json / .env")

    total = sum(1 for entry in app_dir.rglob("*") if entry.is_file())
    size_mb = sum(
        entry.stat().st_size for entry in app_dir.rglob("*") if entry.is_file()
    ) / (1024 * 1024)
    _log(f"      探测树就绪：{total} 个文件 / {size_mb:.1f} MB")
    return {
        "files": total,
        "size_mb": round(size_mb, 1),
        "console_fingerprint": console_stamp["console_fingerprint"],
        "console_files": console_stamp["console_files"],
        "api_contract": console_stamp["api_contract"],
        "notices": notices_info,
        "dev_path_hits": dev_hits,
        "skipped_windows_parts": [
            "runtime/：离线 CPython 运行时（复制构建机 Windows CPython 安装 + win32 依赖），Linux 无此安装；"
            "探测树 runtime/Lib/site-packages 下只有构建 venv 的 *.dist-info 元数据（供声明生成器读），无代码，不进升级包",
            "A1–A13 剪枝 + 导入守卫自检：须在 Windows python.exe 上跑",
            "运行时自检（_validate_runtime）：须 Windows python.exe + tkinter + pywin32",
            "THIRD-PARTY-NOTICES.txt：Linux 探测口径——由构建 venv 的 dist-info 现算（见 notices 段），"
            "非 Windows payload 实装；sbom-cyclonedx.json：docs/compliance/ 生成物原样入树（generate_sbom.py 真生成，固定输入）",
            "合规门禁 sbom_audit.py --check：只认 Windows payload 的 runtime/，Linux 上无法跑",
        ],
    }


def _pe_timestamp_offset(exe: Path) -> Optional[int]:
    """PE TimeDateStamp 的文件偏移（DOS 头 e_lfanew + 8），读不到返回 None。"""
    try:
        data = exe.read_bytes()[:4096]
        if data[:2] != b"MZ":
            return None
        (e_lfanew,) = __import__("struct").unpack_from("<I", data, 0x3C)
        if data[e_lfanew:e_lfanew + 4] != b"PE\0\0":
            return None
        return e_lfanew + 8
    except (OSError, Exception):  # noqa: BLE001 - 读不到就按无时间戳位处理
        return None


def _content_sha256_masking_pe_timestamp(exe: Path) -> Tuple[str, Optional[int]]:
    """除 PE 时间戳外的内容哈希：把 4 字节 TimeDateStamp 置零后再算 sha256。"""
    raw = exe.read_bytes()
    offset = _pe_timestamp_offset(exe)
    if offset is not None:
        raw = raw[:offset] + b"\0\0\0\0" + raw[offset + 4:]
    return hashlib.sha256(raw).hexdigest(), offset


def _diff_ranges(a: bytes, b: bytes) -> List[Dict[str, Any]]:
    """两字节串的差异区间（合并连续差异，便于逐项说明）。"""
    ranges: List[Dict[str, Any]] = []
    start: Optional[int] = None
    for index in range(min(len(a), len(b))):
        if a[index] != b[index]:
            if start is None:
                start = index
        elif start is not None:
            ranges.append({"start": start, "end": index - 1, "length": index - start})
            start = None
    if start is not None:
        ranges.append({"start": start, "end": min(len(a), len(b)) - 1,
                       "length": min(len(a), len(b)) - start})
    if len(a) != len(b):
        ranges.append({"start": min(len(a), len(b)), "end": max(len(a), len(b)) - 1,
                       "length": abs(len(a) - len(b)), "note": "长度差异"})
    return ranges


def _tmp_free_bytes() -> int:
    usage = shutil.disk_usage(tempfile.gettempdir())
    return usage.free


#: NSIS fixture 文件的归一化 mtime（1980-01-01 UTC，与 make_release 的
#: FIXED_ZIP_TIME 同口径）。makensis 会把源文件的 mtime 写进安装器数据块，
#: 生成文件（Jarvis.bat / START-HERE.txt / 空桩）的 mtime 若为构建时刻，
#: 两次编译的 exe 字节必然不同——必须钉死。
NSIS_FIXTURE_MTIME = 315532800  # 1980-01-01T00:00:00Z


def _build_nsis_fixture(app_dir: Path, fixture_dir: Path, *, version: str) -> Dict[str, Any]:
    """按 NSI 核对块搭 fixture 树：探测树里的必备文件 + runtime 空桩。"""
    if fixture_dir.exists():
        shutil.rmtree(fixture_dir)
    fixture_dir.mkdir(parents=True)
    missing = []
    for rel in NSIS_REQUIRED_FILES:
        if rel in ("runtime/python.exe", "runtime/pythonw.exe"):
            # 空桩：只满足 NSI「文件在位」核对，不代表可运行；用途见模块 docstring。
            target = fixture_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"")
            continue
        source = app_dir / rel
        if not source.is_file():
            missing.append(rel)
            continue
        target = fixture_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    if missing:
        raise SystemExit(f"NSIS fixture 缺必备文件：{missing}")
    icon = app_dir / "assets" / "jarvis.ico"
    if icon.is_file():
        target = fixture_dir / "assets" / "jarvis.ico"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icon, target)
    # 钉死全部 fixture 文件的 mtime（见 NSIS_FIXTURE_MTIME）：copy2 保留的
    # 源 mtime 在两次构建间本就一致，但生成文件与空桩的 mtime 是构建时刻。
    for path in fixture_dir.rglob("*"):
        if path.is_file():
            os.utime(path, (NSIS_FIXTURE_MTIME, NSIS_FIXTURE_MTIME))
    size = sum(p.stat().st_size for p in fixture_dir.rglob("*") if p.is_file())
    return {"files": len(NSIS_REQUIRED_FILES) + (1 if icon.is_file() else 0),
            "size_bytes": size,
            "runtime_stubs": ["runtime/python.exe", "runtime/pythonw.exe"],
            "mtime_normalized_to": "1980-01-01T00:00:00Z",
            "note": "fixture 只验 makensis 字节确定性，不验安装功能；"
                    "runtime 两文件为空桩（NSI 只核在位）。"}


def _compile_nsis(work_dir: Path, fixture_dir: Path, *, version: str) -> Dict[str, Any]:
    """用 makensis 编 NSI（签名前）。返回 exe 信息 + 时间戳位。"""
    nsis_dir = work_dir / "nsis"
    nsis_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / "installer" / "jarvis-setup.nsi", nsis_dir / "jarvis-setup.nsi")
    # OutFile 是相对 NSI 所在目录的 ../dist/...，makensis 不会自动建目录。
    # 合线口径（Phase 3 收口）：NSI 只认 !define VERSION 注入点（版本号唯一来源，
    # 见 tests/test_version_consistency.py），File /r 与 OutFile 均用
    # ../dist/Jarvis-${VERSION} 字面路径——fixture 须直接组装在该位置，
    # 不再经 -DJARVIS_PAYLOAD_DIR 传入；版本用 -DVERSION 覆盖。
    (work_dir / "dist").mkdir(parents=True, exist_ok=True)
    fixture_size = sum(p.stat().st_size for p in fixture_dir.rglob("*") if p.is_file())
    tmp_free = _tmp_free_bytes()
    _log(f"      /tmp 余量 {tmp_free / 1024 / 1024:.0f} MB；fixture {fixture_size} 字节")
    if fixture_size * 3 > tmp_free:
        raise SystemExit(
            "makensis 临时空间不足：fixture 约 "
            f"{fixture_size} 字节，/tmp 余量 {tmp_free} 字节。"
            "makensis 用 tmpfile() 在 /tmp 中转数据且 TMPDIR 不被认（0.8.0 六连败教训）。"
            "先清磁盘配额（删已关闭段的 qc-tmp 等），或按 packaging/toolchain.py::"
            "MAKENSIS_TMP_RULE 把 temp 改走纯 tmpfs 后重试。"
        )
    proc = _run(
        ["makensis", f"-DVERSION={version}", "jarvis-setup.nsi"],
        cwd=nsis_dir,
    )
    if proc.returncode != 0:
        raise SystemExit(f"makensis 编译失败（exit {proc.returncode}），详见上方输出。")
    candidates = list(work_dir.rglob(f"Jarvis-{version}-Setup.exe")) + \
        list(nsis_dir.rglob(f"Jarvis-{version}-Setup.exe"))
    exe = next((p for p in candidates if p.is_file()), None)
    if exe is None:
        raise SystemExit(
            f"makensis 退出 0 但找不到 Jarvis-{version}-Setup.exe"
            f"（搜过 {work_dir} 与 {nsis_dir}）"
        )
    raw_sha = _sha256_file(exe)
    content_sha, ts_offset = _content_sha256_masking_pe_timestamp(exe)
    _log(f"      安装器 -> {exe.relative_to(work_dir)}，"
         f"{exe.stat().st_size} 字节，sha256 {raw_sha[:12]}…")
    _log(f"      PE 时间戳位：{'偏移 ' + str(ts_offset) if ts_offset is not None else '未找到（不掩码）'}；"
         f"除时间戳外内容哈希 {content_sha[:12]}…")
    return {
        "path": exe.relative_to(work_dir).as_posix(),
        "size": exe.stat().st_size,
        "sha256": raw_sha,
        "content_sha256_excl_pe_timestamp": content_sha,
        "pe_timestamp_offset": ts_offset,
    }


def _build_once(run_dir: Path, *, version: str, released_at: str,
                skip_nsis: bool, nsis_version: str,
                sign_installer: bool = False) -> Dict[str, Any]:
    """一次构建：护栏 → 探测树 → make_release →（makensis）→ 产物清单。"""
    python = sys.executable
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    app_dir = run_dir / "app"
    release_dir = run_dir / "release"
    child_env, env_removed = _child_env()

    _log("[1/6] 工具链自检（Linux 链）")
    toolchain.require("linux")

    _log("[2/6] 前置检查：env_guard + 前端护栏")
    proc = _run([python, str(PACKAGING_DIR / "env_guard.py"), "--repo", str(REPO_ROOT)], env=child_env)
    if proc.returncode != 0:
        raise SystemExit(f"env_guard 未通过（exit {proc.returncode}），见上方输出。")
    proc = _run([python, str(REPO_ROOT / "scripts" / "check_frontend_guardrails.py"), "all"], env=child_env)
    if proc.returncode != 0:
        raise SystemExit(f"前端护栏未通过（exit {proc.returncode}），见上方输出。")

    app_info = _stage_linux_app_tree(app_dir, version=version, released_at=released_at)

    _log("[4/6] 生成升级发布包（make_release，--released-at 已钉死全部时间源）")
    proc = _run([
        python, str(PACKAGING_DIR / "make_release.py"),
        "--app-root", str(app_dir), "--out", str(release_dir),
        "--version", version, "--released-at", released_at,
        "--notes", (f"Jarvis · 贾维斯 {version}：Linux 可重现验证探测包（"
                    "探测树，无 runtime/；声明由构建 venv 现算、sbom 为 docs/compliance/ 生成物）；"
                    "不含模型权重、不含任何密钥。"),
    ], env=child_env)
    if proc.returncode != 0:
        raise SystemExit(f"make_release 失败（exit {proc.returncode}），见上方输出。")

    nsis_info: Optional[Dict[str, Any]] = None
    if not skip_nsis:
        _log("[5/6] NSIS 交叉编译（makensis，fixture 树，签名前）")
        # fixture 直接组装在 NSI 的 File /r 位置（见 _compile_nsis 注释），
        # 即 run_dir/dist/Jarvis-{version}/。
        fixture_dir = run_dir / "dist" / f"Jarvis-{version}"
        fixture_info = _build_nsis_fixture(app_dir, fixture_dir, version=version)
        nsis_info = _compile_nsis(run_dir, fixture_dir, version=nsis_version)
        nsis_info["fixture"] = fixture_info
        shutil.rmtree(fixture_dir, ignore_errors=True)
    else:
        _log("[5/6] 跳过 NSIS（--skip-nsis）")

    signing_info: Optional[Dict[str, Any]] = None
    if sign_installer:
        # E10 签名+校验步骤：失败即停（在写 probe-manifest/manifest 之前），
        # 绝不产出「未签名却报成功」的流水线结果。
        _log("[5b/6] 安装器签名 + 验签（installer_signing，失败即停）")
        if nsis_info is None:
            raise SystemExit(
                "已启用 --sign-installer 但没有 NSIS 安装器可签（--skip-nsis）："
                "无签即停，拒绝继续。"
            )
        unsigned_exe = run_dir / nsis_info["path"]
        try:
            record = installer_signing.sign_installer(unsigned_exe)
        except installer_signing.SigningError as exc:
            raise SystemExit(f"安装器签名/验签失败，流水线停止：{exc}") from exc
        signed_exe = Path(record["output"])
        signing_info = {
            "input": nsis_info["path"],
            "output": signed_exe.relative_to(run_dir).as_posix(),
            "size": signed_exe.stat().st_size,
            "sha256": _sha256_file(signed_exe),
            "cert": record["cert"],
            "tsa": record["tsa"],
            "verify": record["verify"],
        }
        _log(f"      已签名 -> {signing_info['output']}，{signing_info['size']} 字节，"
             f"sha256 {signing_info['sha256'][:12]}…，验签 {record['verify']}")
        _log(f"      证书 {record['cert']}  TSA {record['tsa']}")

    _log("[6/6] 写 probe-manifest 与产物清单")
    head_sha, head_time = _git_head()
    probe = {
        "schema": "jarvis.repro-probe/1",
        "version": version,
        "released_at": released_at,
        "git_head": head_sha,
        "git_head_time": head_time,
        "git_clean": _git_clean(),
        "python": sys.version.split()[0],
        "env_removed_for_build": env_removed,
        "toolchain": {
            item.name: {"required": item.required, "found": item.found,
                        "status": item.status}
            for item in toolchain.check_all("linux").items
        },
        "app_tree": app_info,
        "nsis": nsis_info,
        "signing": signing_info,
    }
    (run_dir / "probe-manifest.json").write_text(
        json.dumps(probe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest = _manifest_for_dir(run_dir)
    return {"run_dir": run_dir, "probe": probe, "manifest": manifest}


def _compare_manifests(a: List[Dict[str, Any]], b: List[Dict[str, Any]]) -> Dict[str, Any]:
    """逐项比对两份产物清单。NSIS exe 单独按内容哈希（除 PE 时间戳外）比对（见调用方）。"""
    by_path_a = {item["path"]: item for item in a}
    by_path_b = {item["path"]: item for item in b}
    rows: List[Dict[str, Any]] = []
    all_paths = sorted(set(by_path_a) | set(by_path_b))
    for rel in all_paths:
        ia, ib = by_path_a.get(rel), by_path_b.get(rel)
        if ia is None or ib is None:
            rows.append({"path": rel, "result": "仅一侧有",
                         "size_a": ia["size"] if ia else None,
                         "size_b": ib["size"] if ib else None,
                         "sha256_equal": False, "note": "文件列表不一致"})
            continue
        rows.append({
            "path": rel,
            "result": "一致" if ia["sha256"] == ib["sha256"] else "差异",
            "size_a": ia["size"], "size_b": ib["size"],
            "sha256_equal": ia["sha256"] == ib["sha256"],
            "sha256_a": ia["sha256"], "sha256_b": ib["sha256"],
            "note": "" if ia["sha256"] == ib["sha256"] else "内容哈希不同",
        })
    return {"rows": rows}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="一键可重现打包（Linux 交叉验证入口）：干净克隆 → 产物清单；"
                    "--verify-repro 做两次构建并逐项比对。"
    )
    parser.add_argument("--out", default=None, help="输出目录（默认仓库根 dist/repro）")
    parser.add_argument("--released-at", default=None,
                        help="时间钉（默认 HEAD 提交时间；也可由 SOURCE_DATE_EPOCH 环境变量给秒级时间戳）")
    parser.add_argument("--verify-repro", action="store_true", help="连续两次构建并逐项比对")
    parser.add_argument("--skip-nsis", action="store_true", help="跳过 makensis 交叉编译")
    parser.add_argument("--sign-installer", action="store_true",
                        help="NSIS 后签名+验签（E10；证书经 JARVIS_SIGN_CERT/JARVIS_SIGN_KEY 注入，"
                             "默认自签证书；无签/签坏即停。也可用 JARVIS_SIGN_INSTALLER=1 启用）")
    parser.add_argument("--nsis-version", default=None,
                        help="NSIS 安装器版本（默认 APP_VERSION；NSI 默认 VERSION 与真源一致，可用 -DVERSION 覆盖）")
    parser.add_argument("--allow-dirty", action="store_true", help="允许脏树构建（默认拒绝；验证数字须用干净树）")
    parser.add_argument("--clean-app-tree", action="store_true", help="构建后删除探测安装树 app/（省配额；产物清单不受影响）")
    args = parser.parse_args(argv)
    sign_installer = args.sign_installer or os.environ.get(
        "JARVIS_SIGN_INSTALLER", ""
    ).strip() in ("1", "true", "yes")
    if sign_installer and args.skip_nsis:
        raise SystemExit(
            "已启用签名（--sign-installer / JARVIS_SIGN_INSTALLER）但同时 --skip-nsis："
            "没有安装器可签，无签即停，拒绝继续。"
        )

    if sys.platform == "win32":
        raise SystemExit("build_release.py 是 Linux 交叉验证入口；Windows 请用 packaging/build_windows_installer.ps1。")

    out_dir = Path(args.out).resolve() if args.out else REPO_ROOT / "dist" / "repro"
    version = _project_version()
    nsis_version = args.nsis_version or version

    if not args.allow_dirty and not _git_clean():
        raise SystemExit(
            "树不干净（git status 有改动/未跟踪文件），拒绝构建：可重现验证须以干净树为准。\n"
            "先提交或清理后再跑；快速迭代可用 --allow-dirty（验证数字不以此为准）。"
        )
    head_sha, head_time = _git_head()
    released_at = args.released_at
    if not released_at:
        sde = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
        if sde:
            released_at = datetime.fromtimestamp(
                int(sde), tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        else:
            released_at = head_time
    _log("=" * 66)
    _log(f"一键可重现打包  version={version}  released_at={released_at}")
    _log(f"  仓库  {REPO_ROOT}  HEAD {head_sha[:12]}（{head_time}）")
    _log(f"  输出  {out_dir}")
    _log("=" * 66)

    out_dir.mkdir(parents=True, exist_ok=True)
    run_a = _build_once(out_dir / "run-a", version=version, released_at=released_at,
                        skip_nsis=args.skip_nsis, nsis_version=nsis_version,
                        sign_installer=sign_installer)
    manifest: List[Dict[str, Any]] = [
        {**item, "run": "run-a"} for item in run_a["manifest"]
    ]

    report: Optional[Dict[str, Any]] = None
    if args.verify_repro:
        _log("")
        _log("=" * 66)
        _log("第二次构建（同树、同 released_at）……")
        _log("=" * 66)
        run_b = _build_once(out_dir / "run-b", version=version, released_at=released_at,
                            skip_nsis=args.skip_nsis, nsis_version=nsis_version,
                            sign_installer=sign_installer)
        # NSIS exe：原始字节含 PE 时间戳，单列内容哈希比对。
        exe_rel_a = run_a["probe"].get("nsis", {}).get("path") if run_a["probe"].get("nsis") else None
        comparison = _compare_manifests(run_a["manifest"], run_b["manifest"])
        exe_notes: List[Dict[str, Any]] = []
        if exe_rel_a and run_a["probe"].get("nsis") and run_b["probe"].get("nsis"):
            na, nb = run_a["probe"]["nsis"], run_b["probe"]["nsis"]
            exe_a = out_dir / "run-a" / na["path"]
            exe_b = out_dir / "run-b" / nb["path"]
            ranges = _diff_ranges(exe_a.read_bytes(), exe_b.read_bytes())
            exe_notes.append({
                "path": na["path"],
                "sha256_a": na["sha256"], "sha256_b": nb["sha256"],
                "sha256_equal": na["sha256"] == nb["sha256"],
                "content_sha256_excl_pe_timestamp_a": na["content_sha256_excl_pe_timestamp"],
                "content_sha256_excl_pe_timestamp_b": nb["content_sha256_excl_pe_timestamp"],
                "content_equal_excl_pe_timestamp":
                    na["content_sha256_excl_pe_timestamp"] == nb["content_sha256_excl_pe_timestamp"],
                "pe_timestamp_offset": na["pe_timestamp_offset"],
                "diff_ranges": ranges,
                "note": "PE 时间戳（4 字节）为已知差异；除此之外内容须逐字节一致。",
            })
        diffs = [r for r in comparison["rows"] if r["result"] != "一致"]
        # exe 行：原始 sha 不同但内容哈希一致时不算未解释差异。
        unexplained = []
        for row in diffs:
            if row["path"].endswith("-signed.exe"):
                # 签名产物含 TSA 时间戳，本就不可字节重现（见模块 docstring）；
                # 两次构建各自签名+验签通过即合格，不计未解释差异。
                row["result"] = "一致（签名产物不参与字节重现）"
                row["note"] = "签名含时间戳；两次构建均已各自验签通过"
                continue
            if exe_rel_a and row["path"].endswith(exe_rel_a):
                note = next((n for n in exe_notes if n["path"] == exe_rel_a), None)
                if note and note["content_equal_excl_pe_timestamp"]:
                    row["result"] = "一致（除 PE 时间戳外）"
                    row["note"] = "仅 PE 时间戳 4 字节不同（见 exe_notes.diff_ranges）"
                    continue
            unexplained.append(row)
        report = {
            "schema": "jarvis.repro-report/1",
            "version": version,
            "released_at": released_at,
            "git_head": head_sha,
            "comparison": comparison,
            "exe_notes": exe_notes,
            "unexplained_diffs": unexplained,
            "verdict": "PASS" if not unexplained else "FAIL",
        }
        (out_dir / "repro-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        manifest.extend({**item, "run": "run-b"} for item in run_b["manifest"])
        _log("")
        _log(f"可重现验证：{len(comparison['rows'])} 项，"
             f"{sum(1 for r in comparison['rows'] if r['result'] == '一致')} 项一致，"
             f"{len(unexplained)} 项未解释差异 → {report['verdict']}")
        for row in comparison["rows"]:
            if row["result"] != "一致":
                _log(f"  [{row['result']}] {row['path']}：{row['note']}"
                     f"（{row['size_a']} vs {row['size_b']} 字节）")

    (out_dir / "manifest.json").write_text(
        json.dumps({
            "schema": "jarvis.repro-manifest/1",
            "version": version,
            "released_at": released_at,
            "git_head": head_sha,
            "runs": ["run-a"] + (["run-b"] if args.verify_repro else []),
            "items": manifest,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if args.clean_app_tree:
        for run in ("run-a", "run-b") if args.verify_repro else ("run-a",):
            shutil.rmtree(out_dir / run / "app", ignore_errors=True)
        _log("已按 --clean-app-tree 删除探测安装树 app/（产物清单不受影响）")

    _log("")
    _log(f"完成：{out_dir / 'manifest.json'}")
    if report is not None:
        _log(f"比对报告：{out_dir / 'repro-report.json'} → {report['verdict']}")
        return 0 if report["verdict"] == "PASS" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
