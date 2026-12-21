#!/usr/bin/env python
"""LGPL 材料清单审计（lxml wheel 内置 libiconv 静态链接）。

背景（2026-12-12 核实报告 LXML-WHEEL-LGPL-核实报告-20261212.md）：
随包 ``lxml-6.1.3-cp312-cp312-win_amd64.whl`` 把 GNU libiconv 以静态库
``iconv_a.lib`` 链入 ``etree.cp312-win_amd64.pyd``（零 DLL、导入表无
iconv），实际资产为 libxml2-win-binaries release ``2026.05.17`` 的
``iconv-1.17.1.win64.zip``：头文件版本 GNU libiconv 1.17，源码树是
winlibs/libiconv 移植树 commit ``880a1fa8…`` 加 ``libiconv.patch``
（仅 MSVC 工程文件调整）。只提供 GNU 官方 ``libiconv-1.17.tar.gz``
不等于提供与二进制对应的完整源码。

本模块是材料审计的唯一口径，供 ``sbom_audit.py --check`` 与
``verify_package_compliance.py`` 共用，替代旧的「只查两个文件名」检查：

* 必需材料齐全，逐份 SHA-256 / 字节数与本模块钉死的期望值一致；
* 材料目录内 ``MANIFEST.json`` 与期望清单一致（版本/来源/哈希/许可证）；
* GNU 上游包签名验证结果在案（签署者指纹钉死；本机有 gpg 且材料含
  ``gnu-keyring.gpg`` 时现场复验，复验失败即问题）；
* ``build.ps1`` + ``libiconv.patch`` 在 win-binaries 包内且哈希一致；
* LGPL-2.1 全文 / libiconv-NOTICE / SOURCE-OFFER 存在且口径正确
  （含「不得宣称放 DLL 即可替换」类错误表述的拦截）；
* SBOM 含 native 组件且版本/许可证与期望一致（传入 SBOM 路径时）；
* 两项显式证据检查位（fail-closed，绝不手工标记）：
  ``evidence/cp312-build-provenance.json``（6.1.3 cp312 那次 CI 的原始
  构建记录）与 ``evidence/relink-rehearsal.json``（改 libiconv → 重建
  → 替换 → 自检的实际演练记录）。证据文件缺失或字段不全即报缺项。

材料目录解析顺序：显式参数 > ``dist/release-gate/lgpl-sources``
（构建产物位）> ``packaging/lgpl-sources``（仓内源材料正典）。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

#: 发行实际使用的 wheel（uv.lock 锁定，核实报告 §1）。
WHEEL_FILENAME = "lxml-6.1.3-cp312-cp312-win_amd64.whl"
WHEEL_SHA256 = "3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c"

#: GNU libiconv 1.17 签署者（Bruno Haible）主密钥指纹，核实报告 §6.2。
GNU_SIGNER_FINGERPRINT = "9001B85AF9E1B83DF1BDA942F5BE8B267C6A406D"

#: 必需材料：文件名 → (sha256, 字节数, 组件, 版本, 许可证, 上游来源, 与发行二进制关系)。
#: 哈希为 2026-12-12 下载实测并与核实报告 §2/§6.2 逐项比对一致。
EXPECTED_MATERIALS: Dict[str, Dict[str, Any]] = {
    "lxml-6.1.3.tar.gz": {
        "sha256": "45222d94ddd511536f3b2f7d9deae3b2339b4ce0f075f1ca25703b07cad9dd21",
        "size": 4211198,
        "component": "lxml",
        "version": "6.1.3",
        "license": "BSD-3-Clause",
        "upstream": "https://pypi.org/project/lxml/6.1.3/#files",
        "relation": "使用 libiconv 的作品源码（LGPL-2.1 §6 重新链接材料）；"
                    "发行 wheel 由此 sdist 构建，uv.lock 锁定此哈希",
    },
    "libiconv-winlibs-880a1fa8.tar.gz": {
        "sha256": "89dd45d7f074ddae04dcd25cc4ceace3432c04b72dc36a6508854aac713f3eb6",
        "size": 5313881,
        "component": "libiconv（winlibs 移植树）",
        "version": "1.17.1 资产（GNU libiconv 1.17，winlibs 880a1fa8+patch）",
        "license": "LGPL-2.1",
        "upstream": "https://github.com/winlibs/libiconv/tree/"
                    "880a1fa8b5581e37e136a7b051947d3ea39097b6",
        "relation": "与发行二进制对应的 libiconv 完整源码树："
                    "libxml2-win-binaries 2026.05.17 的 libiconv 子模块指针"
                    "即此 commit，构建 iconv_a.lib 静态链入 etree.pyd",
    },
    "libxml2-win-binaries-2026.05.17.tar.gz": {
        "sha256": "ed1e59196361c8753e2c2d5ce4d2ad5f2c721a1876479f08e918e93c00750813",
        "size": 4264,
        "component": "libxml2-win-binaries（构建脚本与补丁）",
        "version": "2026.05.17",
        "license": "见包内各子模块声明（build.ps1/libiconv.patch 随上游仓库）",
        "upstream": "https://github.com/lxml/libxml2-win-binaries/tree/2026.05.17",
        "relation": "含 build.ps1 与 libiconv.patch：重建 iconv_a.lib 与"
                    "四个 win64 资产的构建脚本/补丁，重新链接必需",
    },
    "libiconv-1.17.tar.gz": {
        "sha256": "8f74213b56238c85a50a5329f77e06198771e70dd9a739779f4c02f65d971313",
        "size": 5413283,
        "component": "GNU libiconv（上游原包）",
        "version": "1.17",
        "license": "LGPL-2.1（库与头文件；iconv 程序/文档为 GPL，不随包）",
        "upstream": "https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.17.tar.gz",
        "relation": "上游基线/溯源对照；不是 1.17.1 资产的完整对应源码，"
                    "不得单独标为对应源码（缺 winlibs 移植层与补丁）",
    },
    "libiconv-1.17.tar.gz.sig": {
        "sha256": "06d1357471c445eb6c0b6a568b79dac3f46003b9efcb5fee2208aad33fc54cab",
        "size": 833,
        "component": "GNU libiconv 1.17 分离签名",
        "version": "1.17",
        "license": "—",
        "upstream": "https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.17.tar.gz.sig",
        "relation": "上游原包真实性证明；签署者 Bruno Haible，"
                    "指纹 9001 B85A F9E1 B83D F1BD A942 F5BE 8B26 7C6A 406D",
    },
    "gnu-keyring.gpg": {
        "sha256": "4ca09b53f83528ed6b73d2e212f03f659fedc7e16da6369f0ae7b6da5c0acf82",
        "size": 3894664,
        "component": "GNU 发布签名公钥环",
        "version": "—",
        "license": "—",
        "upstream": "https://ftp.gnu.org/gnu/gnu-keyring.gpg",
        "relation": "离线复验 libiconv-1.17.tar.gz.sig 的公钥材料",
    },
    "LGPL-2.1.txt": {
        "sha256": "20e50fe7aae3e56378ebf0417d9de904f55a0e61e4df315333e632a4d3555d95",
        "size": 26419,
        "component": "GNU LGPL-2.1 全文",
        "version": "2.1",
        "license": "LGPL-2.1",
        "upstream": "https://www.gnu.org/licenses/old-licenses/lgpl-2.1.txt",
        "relation": "随包 licenses/LGPL-2.1.txt 的同字节副本；与 GNU 1.17 包内 "
                    "COPYING.LIB 差异仅 FSF 地址行与签名示例行",
    },
    "iconv-1.17.1.win64.zip": {
        "sha256": "090225898fc0b37fe1f0d3ecc3938c926de77cd7f8c3636a5c9712b61e7af849",
        "size": 992481,
        "component": "iconv win64 资产（iconv_a.lib）",
        "version": "1.17.1",
        "license": "LGPL-2.1",
        "upstream": "https://github.com/lxml/libxml2-win-binaries/releases/"
                    "download/2026.05.17/iconv-1.17.1.win64.zip",
        "relation": "实际链入 etree.pyd 的静态库本体；重新链接对照/回退",
    },
    "libxml2-2.11.9.win64.zip": {
        "sha256": "ff23c75d4b3991042f9bbe7fd38ccc50616349a3c1b583c328d996be22e52b64",
        "size": 3455109,
        "component": "libxml2 win64 资产（libxml2_a.lib）",
        "version": "2.11.9（winlibs 安全补丁版）",
        "license": "MIT",
        "upstream": "https://github.com/lxml/libxml2-win-binaries/releases/"
                    "download/2026.05.17/libxml2-2.11.9.win64.zip",
        "relation": "实际链入 etree.pyd 的静态库本体；头文件与 wheel 随包头逐字节一致",
    },
    "libxslt-1.1.45.win64.zip": {
        "sha256": "e6fcfa1cf6719630e83c39a5448687db65084b0a375af366c9a857b62c3e4bf7",
        "size": 461024,
        "component": "libxslt/libexslt win64 资产（libxslt_a.lib/libexslt_a.lib）",
        "version": "1.1.45 / libexslt 0.8.25",
        "license": "MIT",
        "upstream": "https://github.com/lxml/libxml2-win-binaries/releases/"
                    "download/2026.05.17/libxslt-1.1.45.win64.zip",
        "relation": "实际链入 etree.pyd 的静态库本体；头文件与 wheel 随包头逐字节一致",
    },
    "zlib-1.3.2.win64.zip": {
        "sha256": "e1c1bcaa1dea202057f96614565c5773ee9c9be7033b470f2b746ab8a9070f01",
        "size": 206914,
        "component": "zlib win64 资产（zlib.lib）",
        "version": "1.3.2",
        "license": "Zlib",
        "upstream": "https://github.com/lxml/libxml2-win-binaries/releases/"
                    "download/2026.05.17/zlib-1.3.2.win64.zip",
        "relation": "实际链入 etree.pyd 的静态库本体；头文件与 wheel 随包头逐字节一致",
    },
}

#: win-binaries 包内必需成员（重新链接材料）及其 SHA-256（核实报告 §5.2 实测）。
EXPECTED_WIN_BINARIES_MEMBERS: Dict[str, str] = {
    "build.ps1": "bca4e9486154340e6ebd285dc4aac12835d212aba7cfb1766f6ef72b0d136e53",
    "libiconv.patch": "bcdef004ed4e1d2bf7569e2ba16236dd6b9e37b2658647626b9f7aba40a5b4bb",
}

#: SBOM / NOTICES 必须正确列示的 lxml native 组件：名称 → (版本, 许可证)。
#: 版本依据核实报告 §2（wheel 随包头 + sdist pyproject 钉版 + 资产名三路互证）。
NATIVE_COMPONENTS: Dict[str, Tuple[str, str]] = {
    "libiconv": ("1.17.1", "LGPL-2.1"),
    "libxml2": ("2.11.9", "MIT"),
    "libxslt": ("1.1.45", "MIT"),
    "libexslt": ("0.8.25", "MIT"),
    "zlib": ("1.3.2", "Zlib"),
    # CPython 运行时随包组件（bzip2/CPython 核查 2026-12-13）。
    "cpython": ("3.12.14", "PSF-2.0"),
    "bzip2": ("1.0.8", "bzip2-1.0.8"),
    # 增量去重引擎随包单 exe（B09，runtime-restic/restic.exe）。
    "restic": ("0.20.0", "BSD-2-Clause"),
}

#: 证据检查位：相对材料目录的路径 → 必需字段（字段齐全且值校验通过才算数）。
EVIDENCE_SLOTS: Dict[str, Tuple[str, ...]] = {
    "evidence/cp312-build-provenance.json": (
        "wheel_filename", "wheel_sha256", "workflow_run_url",
        "asset_release", "retrieved_at",
    ),
    "evidence/relink-rehearsal.json": (
        "performed_at", "machine", "toolchain", "steps_log_sha256",
        "result", "self_check",
    ),
}

#: 声明文本中禁止出现的错误口径（核实报告 §4/§6.3 订正项）。
FORBIDDEN_CLAIMS: Tuple[str, ...] = (
    "用户可直接替换 libiconv-2.dll",
    "放入 lxml 目录用户可直接替换",
    "未标注（参考上游 libiconv 1.17）",
    "以 libiconv 1.17 官方源码包作为对应",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_materials_dir(
    explicit: Optional[Path], repo_root: Optional[Path]
) -> Optional[Path]:
    """解析材料目录：显式 > dist 构建产物位 > packaging 仓内源材料。"""
    candidates: List[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    if repo_root is not None:
        candidates.append(Path(repo_root) / "dist" / "release-gate" / "lgpl-sources")
        candidates.append(Path(repo_root) / "packaging" / "lgpl-sources")
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[0] if candidates else None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _check_material_files(materials: Path, problems: List[str]) -> None:
    for filename, expected in EXPECTED_MATERIALS.items():
        path = materials / filename
        if not path.is_file():
            problems.append(f"LGPL 材料缺失：lgpl-sources/{filename}")
            continue
        size = path.stat().st_size
        if size != expected["size"]:
            problems.append(
                f"LGPL 材料字节数不一致：{filename} 实测 {size}，"
                f"期望 {expected['size']}"
            )
            continue
        actual = sha256_file(path)
        if actual != expected["sha256"]:
            problems.append(
                f"LGPL 材料 SHA-256 不一致：{filename} 实测 {actual}，"
                f"期望 {expected['sha256']}"
            )


def _check_manifest(materials: Path, problems: List[str]) -> Dict[str, Any]:
    manifest_path = materials / "MANIFEST.json"
    if not manifest_path.is_file():
        problems.append("LGPL 材料清单缺失：lgpl-sources/MANIFEST.json")
        return {}
    try:
        manifest = json.loads(_read_text(manifest_path))
    except json.JSONDecodeError as exc:
        problems.append(f"lgpl-sources/MANIFEST.json 不是合法 JSON：{exc}")
        return {}
    entries = {
        str(entry.get("file")): entry
        for entry in manifest.get("materials") or []
        if isinstance(entry, dict)
    }
    for filename, expected in EXPECTED_MATERIALS.items():
        entry = entries.get(filename)
        if entry is None:
            problems.append(f"MANIFEST.json 未登记材料：{filename}")
            continue
        for key in ("sha256", "size", "component", "version", "license",
                    "upstream", "relation"):
            if entry.get(key) != expected[key]:
                problems.append(
                    f"MANIFEST.json 与期望不一致：{filename}.{key} "
                    f"登记 {entry.get(key)!r}，期望 {expected[key]!r}"
                )
    extra = sorted(set(entries) - set(EXPECTED_MATERIALS))
    if extra:
        problems.append("MANIFEST.json 登记了期望清单外材料：" + "、".join(extra))
    signature = manifest.get("gnu_signature") or {}
    if signature.get("signer_fingerprint") != GNU_SIGNER_FINGERPRINT:
        problems.append(
            "MANIFEST.json 上游签名验证结果缺失或指纹不一致"
            f"（期望 {GNU_SIGNER_FINGERPRINT}）"
        )
    if signature.get("result") != "good":
        problems.append("MANIFEST.json 上游签名验证结果不是 good")
    return manifest


def _verify_gnu_signature_live(materials: Path, problems: List[str]) -> None:
    """本机有 gpg 时现场复验 GNU 签名；无 gpg 时以 MANIFEST 在案结果为准。"""
    gpg = shutil.which("gpg")
    sig = materials / "libiconv-1.17.tar.gz.sig"
    tarball = materials / "libiconv-1.17.tar.gz"
    keyring = materials / "gnu-keyring.gpg"
    if not gpg or not (sig.is_file() and tarball.is_file() and keyring.is_file()):
        return
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "gnupg"
        home.mkdir(mode=0o700)
        # 继承父进程环境，只覆盖 GNUPGHOME：Windows runner 上整体替换
        # env 会剥掉 SystemRoot/APPDATA/USERPROFILE 等必需变量，
        # gpg/gpg-agent 启动失败 exit 2（build #12 实测）。
        env = dict(os.environ)
        env["GNUPGHOME"] = str(home)
        try:
            # 免 import：--no-default-keyring --keyring 直接指定随包
            # gnu-keyring.gpg，避免 Git for Windows gpg 在临时 homedir
            # 内 import/建 trustdb/agent 启动 exit 2（build #12 实测）。
            # --trust-model always 只放行信任模型，签名有效性仍由
            # VALIDSIG 指纹钉死校验。
            # keyring 复制进 homedir 用相对文件名：Windows 盘符绝对
            # 路径（D:/...）被 gpg 当 key resource URL 拒绝
            # （invalid key resource URL，run #16 raw log 实测）。
            shutil.copyfile(keyring, home / "gnu-keyring.gpg")
            proc = subprocess.run(
                [gpg, "--batch", "--no-tty", "--homedir", "gnupg",
                 "--no-default-keyring", "--keyring", "gnu-keyring.gpg",
                 "--trust-model", "always",
                 "--status-fd", "1", "--verify",
                 str(sig.resolve()), str(tarball.resolve())],
                capture_output=True, text=True, timeout=120, env=env,
                cwd=tmp,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            problems.append(f"GNU 签名现场复验无法执行：{exc}")
            return
    output = (proc.stdout or "") + (proc.stderr or "")
    if "VALIDSIG " + GNU_SIGNER_FINGERPRINT not in output:
        tail = (proc.stderr or proc.stdout or "").strip()[-500:]
        problems.append(
            "GNU 签名现场复验失败：未见 VALIDSIG "
            + GNU_SIGNER_FINGERPRINT
            + f"（gpg exit {proc.returncode}：{tail}）"
        )


def _check_win_binaries_members(materials: Path, problems: List[str]) -> None:
    archive = materials / "libxml2-win-binaries-2026.05.17.tar.gz"
    if not archive.is_file():
        return  # 缺失已在材料文件检查中报告
    try:
        with tarfile.open(archive, "r:gz") as tar:
            members = {
                Path(member.name).name: member
                for member in tar.getmembers() if member.isfile()
            }
            for name, expected_sha in EXPECTED_WIN_BINARIES_MEMBERS.items():
                member = members.get(name)
                if member is None:
                    problems.append(
                        f"win-binaries 包内缺少重新链接材料：{name}"
                    )
                    continue
                handle = tar.extractfile(member)
                data = handle.read() if handle is not None else b""
                actual = hashlib.sha256(data).hexdigest()
                if actual != expected_sha:
                    problems.append(
                        f"win-binaries 包内 {name} SHA-256 不一致："
                        f"实测 {actual}，期望 {expected_sha}"
                    )
    except (OSError, tarfile.TarError) as exc:
        problems.append(f"win-binaries 包无法读取：{exc}")


def _check_declarations(
    materials: Path, app: Optional[Path], problems: List[str]
) -> None:
    offer = _read_text(materials / "SOURCE-OFFER.txt")
    if not offer:
        problems.append("LGPL 源码要约缺失：lgpl-sources/SOURCE-OFFER.txt")
    readme = _read_text(materials / "README.md")
    if not readme:
        problems.append("LGPL 材料来源说明缺失：lgpl-sources/README.md")

    texts: Dict[str, str] = {"SOURCE-OFFER.txt": offer, "README.md": readme}
    if app is not None:
        app_offer = _read_text(app / "licenses" / "LGPL-SOURCE-OFFER.txt")
        if not app_offer:
            problems.append("缺少 LGPL 源码要约：licenses/LGPL-SOURCE-OFFER.txt")
        elif offer and app_offer != offer:
            problems.append(
                "lgpl-sources/SOURCE-OFFER.txt 与包内 "
                "licenses/LGPL-SOURCE-OFFER.txt 不一致"
            )
        notice = _read_text(app / "licenses" / "libiconv-NOTICE.txt")
        if not notice:
            problems.append("缺少 libiconv 声明：licenses/libiconv-NOTICE.txt")
        texts["libiconv-NOTICE.txt"] = notice
        lgpl_text = _read_text(app / "licenses" / "LGPL-2.1.txt")
        if "gnu lesser general public license" not in lgpl_text.casefold():
            problems.append("licenses/LGPL-2.1.txt 不是 LGPL-2.1 全文")
        notices = _read_text(app / "THIRD-PARTY-NOTICES.txt")
        if notices:
            texts["THIRD-PARTY-NOTICES.txt"] = notices

    for label, text in texts.items():
        if not text:
            continue
        for claim in FORBIDDEN_CLAIMS:
            if claim in text:
                problems.append(f"{label} 含已订正的错误口径：{claim}")
    if offer:
        for marker in (
            "1.17.1", "880a1fa8", "libiconv.patch", "静态链接",
            "lxml-6.1.3.tar.gz", "libiconv-winlibs-880a1fa8.tar.gz",
            "libiconv-1.17.tar.gz", "3 年",
        ):
            if marker not in offer:
                problems.append(f"SOURCE-OFFER.txt 缺少关键内容：{marker}")


def _check_sbom_native(sbom_path: Optional[Path], problems: List[str]) -> None:
    if sbom_path is None:
        return
    if not Path(sbom_path).is_file():
        problems.append(f"SBOM 文件不存在，无法核对 native 组件：{sbom_path}")
        return
    try:
        data = json.loads(_read_text(Path(sbom_path)))
    except json.JSONDecodeError as exc:
        problems.append(f"SBOM 不是合法 JSON：{exc}")
        return
    found: Dict[str, Dict[str, Any]] = {}
    for component in data.get("components") or []:
        name = str(component.get("name") or "").strip().lower()
        if name in NATIVE_COMPONENTS:
            found[name] = component
    for name, (version, license_) in NATIVE_COMPONENTS.items():
        component = found.get(name)
        if component is None:
            problems.append(f"SBOM 缺少 native 组件：{name} {version}（{license_}）")
            continue
        if str(component.get("version")) != version:
            problems.append(
                f"SBOM native 组件版本不一致：{name} 写着 "
                f"{component.get('version')}，期望 {version}"
            )
        licenses = json.dumps(component.get("licenses") or [], ensure_ascii=False)
        if license_ not in licenses:
            problems.append(
                f"SBOM native 组件许可证不一致：{name} 未列 {license_}"
            )


def _check_evidence_slots(materials: Path, problems: List[str]) -> None:
    """显式证据检查位：证据文件存在且字段齐全才过，缺失即 fail-closed。"""
    for relative, required_fields in EVIDENCE_SLOTS.items():
        path = materials / relative
        label = {
            "evidence/cp312-build-provenance.json":
                "cp312 构建来源证据（6.1.3 cp312 CI 原始记录）",
            "evidence/relink-rehearsal.json":
                "重新链接演练证据（改 libiconv→重建→替换→自检）",
        }[relative]
        if not path.is_file():
            problems.append(f"缺少{label}：lgpl-sources/{relative}")
            continue
        try:
            evidence = json.loads(_read_text(path))
        except json.JSONDecodeError as exc:
            problems.append(f"{label}不是合法 JSON：{relative}（{exc}）")
            continue
        missing = [f for f in required_fields if not evidence.get(f)]
        if missing:
            problems.append(
                f"{label}字段不全：{relative} 缺 " + "、".join(missing)
            )
            continue
        if relative.endswith("cp312-build-provenance.json"):
            if evidence.get("wheel_filename") != WHEEL_FILENAME:
                problems.append(
                    f"{label} wheel 文件名不一致：{evidence.get('wheel_filename')}"
                )
            if evidence.get("wheel_sha256") != WHEEL_SHA256:
                problems.append(f"{label} wheel SHA-256 与 uv.lock 锁定值不一致")
            if evidence.get("asset_release") != "2026.05.17":
                problems.append(
                    f"{label}资产 release 不一致：{evidence.get('asset_release')}"
                )
        if relative.endswith("relink-rehearsal.json"):
            if evidence.get("result") != "pass":
                problems.append(f"{label}结果不是 pass：{evidence.get('result')}")
            log_sha = str(evidence.get("steps_log_sha256") or "")
            if len(log_sha) != 64 or any(c not in "0123456789abcdef" for c in log_sha):
                problems.append(f"{label} steps_log_sha256 不是 SHA-256")


def audit_materials(
    materials_dir: Optional[Path],
    *,
    app: Optional[Path] = None,
    sbom_path: Optional[Path] = None,
    require_evidence: bool = True,
) -> List[str]:
    """材料清单审计。返回问题列表；空列表才算通过。

    ``require_evidence`` 只供单元测试构造「材料齐全」场景时显式关闭；
    生产门禁（sbom_audit / verify_package_compliance）一律保持 True，
    证据缺失即 fail-closed 并报明缺哪项，绝不手工标记通过。
    """
    problems: List[str] = []
    if materials_dir is None or not Path(materials_dir).is_dir():
        return [f"LGPL 材料目录不存在：{materials_dir}"]
    materials = Path(materials_dir)
    _check_material_files(materials, problems)
    _check_manifest(materials, problems)
    _verify_gnu_signature_live(materials, problems)
    _check_win_binaries_members(materials, problems)
    _check_declarations(materials, app, problems)
    _check_sbom_native(sbom_path, problems)
    if require_evidence:
        _check_evidence_slots(materials, problems)
    return problems


def manifest_document() -> Dict[str, Any]:
    """生成 MANIFEST.json 内容（与 EXPECTED_MATERIALS 同源，防手写漂移）。"""
    return {
        "schema": "jarvis.lgpl-materials/1",
        "subject": {
            "wheel": WHEEL_FILENAME,
            "wheel_sha256": WHEEL_SHA256,
            "link_mode": "static（iconv_a.lib 链入 etree.cp312-win_amd64.pyd，"
                         "无 libiconv DLL 可替换）",
            "asset_release": "libxml2-win-binaries 2026.05.17",
        },
        "materials": [
            {"file": filename, **expected}
            for filename, expected in EXPECTED_MATERIALS.items()
        ],
        "gnu_signature": {
            "file": "libiconv-1.17.tar.gz.sig",
            "signer": "Bruno Haible (Open Source Development) <bruno@clisp.org>",
            "signer_fingerprint": GNU_SIGNER_FINGERPRINT,
            "signed_at": "2022-05-15",
            "result": "good",
            "note": "密钥 2025-02-10 过期，签时有效；2026-12-12 以材料内 "
                    "gnu-keyring.gpg 实测 Good signature / VALIDSIG 一致",
        },
        "evidence_slots": {
            relative: {"required_fields": list(fields), "status": "missing"}
            for relative, fields in EVIDENCE_SLOTS.items()
        },
    }
