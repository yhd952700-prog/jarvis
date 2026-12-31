#!/usr/bin/env python
"""生成随包分发的 THIRD-PARTY-NOTICES.txt。

为什么要有这个脚本
------------------
旧做法是手工维护 ``packaging/THIRD-PARTY-NOTICES.txt``，于是版本号会漂移：
清单写 ``anthropic==1.4.0 / openai==3.8.0``，实际打进包的是 1.3.0 / 3.13.0；
包里有 ``bcrypt`` / ``google-generativeai``，清单里却没有。

现在改为**以实际打进包的内容为准**：构建时扫描
``<payload>/runtime/Lib/site-packages/*.dist-info`` 生成包清单，
再用 ``packaging/third-party-notices.template.txt`` 的固定说明拼出全文。
手工维护的部分只剩模板里的叙述文字，包名/版本/许可证/文本位置全部现算。

用法::

    # 构建期：把声明写进 payload 程序根目录
    python packaging/third_party_notices.py --app dist/payload/app

    # 校验某个已生成的声明是否与 payload 实装一致（不一致退出码 1）
    python packaging/third_party_notices.py --app dist/payload/app \\
        --check dist/payload/app/THIRD-PARTY-NOTICES.txt

    # 只看会生成什么
    python packaging/third_party_notices.py --app dist/payload/app --stdout
"""
from __future__ import annotations

import argparse
import re
import sys
from itertools import islice
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_FILE = REPO_ROOT / "packaging" / "third-party-notices.template.txt"
REQUIREMENTS_FILE = REPO_ROOT / "requirements.txt"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from src.common import notice_value  # noqa: E402
from src.common.atomic_write import atomic_write_text  # noqa: E402

#: 限制性判定唯一权威 src/common/notice_value.py（notice-check-b）：
#: 子串片段表会漏 plain GPL/BSL/Elastic License 2.0/CC BY-NC/
#: Proprietary/NOASSERTION，已删除不留双判定。

#: 元数据口径与随包文本不一致、必须按随包文本列示的包。
LICENSE_OVERRIDES: Dict[str, Tuple[str, str]] = {
    "pywin32": ("BSD-3-Clause（随包文本）；见第 5 节说明", "win32/license.txt"),
}

#: 许可证 Classifier → 短名。仅覆盖实际出现的值，未知值原样保留 Classifier 尾部。
CLASSIFIER_ALIASES = {
    "MIT License": "MIT",
    "Apache Software License": "Apache-2.0",
    "BSD License": "BSD-3-Clause",
    "Python Software Foundation License": "PSF-2.0",
    "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "The Unlicense (Unlicense)": "Unlicense",
    "Zope Public License": "ZPL-2.1",
}

#: 包内许可证文本可能的名字（大小写不敏感比较）。
CLASSIFIER_ALIASES_CI = {k.lower(): v for k, v in CLASSIFIER_ALIASES.items()}

LICENSE_NAME_PATTERN = re.compile(r"^(licen[cs]e|copying|notice)", re.IGNORECASE)

#: 嵌入层（二进制/子包）里的弱 copyleft 组件：顶层 dist 清单看不到，
#: 但 notices 必须单独列示。构建门禁会校验这些条目仍在。
EMBEDDED_LGPL_COMPONENTS: Tuple[str, ...] = ("adodbapi", "iconv")

#: 必须随包的许可证全文（相对 licenses/）。缺失或内容过短即构建失败。
REQUIRED_LICENSE_FILES: Tuple[str, ...] = (
    "Apache-2.0.txt",
    "libffi-MIT.txt",
    "SQLite-Public-Domain.txt",
    "Tcl-Tk-license.terms",
    "Microsoft-VC-Runtime.txt",
    "React-MIT.txt",
    "pywin32-BSD-3-Clause.txt",
    "expat-MIT.txt",
    "zlib-License.txt",
    "libmpdec-BSD-2-Clause.txt",
    "Unicode-License.txt",
    "Tix-License.txt",
    "LGPL-2.1.txt",
    "adodbapi-LGPL-2.1.txt",
    "libiconv-NOTICE.txt",
    "LGPL-SOURCE-OFFER.txt",
    "fastmcp-slim-Apache-2.0.txt",
    "opentelemetry-util-http-Apache-2.0.txt",
    "proxy_tools-BSD.txt",
    # 前端 bundle 文本（docs/compliance/licenses，随包并集复制）：
    "Workbox-MIT.txt",
    "Monaco-MIT.txt",
    "Xterm-MIT.txt",
    "ReactFlow-MIT.txt",
    "TanStackVirtual-MIT.txt",
    "TanStackTable-MIT.txt",
    "Anser-MIT.txt",
    "ReactMarkdown-MIT.txt",
    "RemarkGfm-MIT.txt",
    "Lowlight-MIT.txt",
    "HastUtilToJsxRuntime-MIT.txt",
    "HighlightJs-BSD-3-Clause.txt",
    "FullCalendar-MIT.txt",
    "Pdfjs-Apache-2.0.txt",
    "ReadExcelFile-MIT.txt",
    "PapaParse-MIT.txt",
    "Fflate-MIT.txt",
    "Saxen-MIT.txt",
    "UnzipperEsm-MIT.txt",
    "WorkerF-MIT.txt",
)
REQUIRED_LICENSE_MIN_BYTES = 500

#: notices 正文必须出现的嵌入组件/义务标记。
EMBEDDED_MARKERS: Tuple[str, ...] = (
    "adodbapi", "iconv", "LGPL-2.1", "静态链接",
    "libiconv-NOTICE.txt", "LGPL-SOURCE-OFFER.txt",
    # iconv 版本口径（2026-12-12 核实订正）：1.17.1 资产 / winlibs 树，
    # 模板回退到「未标注（参考上游 libiconv 1.17）」即构建失败。
    "1.17.1 资产（GNU libiconv 1.17，winlibs 880a1fa8+patch）",
    "libxml2 2.11.9", "libxslt 1.1.45", "libexslt 0.8.25", "zlib 1.3.2",
)

#: 第 7 节五家上游移植模块标记（模板手工章节）：任一缺失即构建失败，
#: 防止模板改版时把五家登记整节丢掉。登记真相源在
#: src/integrations/<家>/SBOM-<家>.json 与 THIRD_PARTY_NOTICES.md，
#: 根 SBOM 组件由 scripts/generate_sbom.py 同源生成。
PORTED_UPSTREAM_MARKERS: Tuple[str, ...] = (
    "## 7. 上游移植模块",
    "NousResearch/hermes-agent",
    "f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785",
    "paperclipai/paperclip",
    "76e93e69032b5e95ea6023fbfba7c8f02b5ffb77",
    "openclaw/openclaw",
    "elie222/rakazo",
    "milind-soni/OpenMausBot",
    "src/integrations/hermes/LICENSE.txt",
    "src/integrations/paperclip/LICENSE.txt",
    "src/integrations/openclaw/LICENSE.txt",
    "src/integrations/rakazo/LICENSE.txt",
    "src/integrations/rakazo/NOTICE.txt",
    "src/integrations/openmausbot/LICENSE.txt",
    "src/integrations/openmausbot/NOTICE.txt",
    # Backend-five batch1 ports living outside src/integrations/<house>/:
    # Hermes provider normalization core + OpenMausBot Event Bus core.
    # Markers keep section 7 from silently dropping them again.
    "provider_normalization.py",
    "src/kernels/event/__init__.py",
    "message_pages.py",
    "computer_status.py",
    "activity.py",
)


#: 第 8 节双引擎随包组件标记（模板手工章节）：任一缺失即构建失败。
#: 登记真相源 compliance/DUAL-ENGINE-SBOM.json（bundled）+
#: packaging/dual-engine-manifest.json（Node 钉版 24.24.0）。
DUAL_ENGINE_MARKERS: Tuple[str, ...] = (
    "## 8. 双引擎（Node sidecar）随包组件",
    "Node.js 24.24.0",
    "runtime-node/node.exe",
    "runtime-node/LICENSE",
    "jarvis-node-sidecar 1.0.0",
    "jarvis-go-engine 1.0.0",
    "typebox 1.4.5",
    "libphonenumber-js 1.13.17",
    "Agno dual-engine review debate",
    "913d32f069ad1f7762e12e010662a1cb4a6b2aa8",
    "CrewAI dual-engine review debate",
    "bb07bbc1418718aea632550b16b7ec3194f1f46e",
    "go-engine/bin/jarvis-go-engine.exe",
    "sidecar/src/server.ts",
    "compliance/DUAL-ENGINE-SBOM.json",
    "packaging/dual-engine-manifest.json",
)


class Distribution:
    __slots__ = ("name", "version", "license", "license_files", "home",
                 "dist_info", "declared")

    def __init__(self, name: str, version: str, license_: str,
                 license_files: List[str], home: str, dist_info: str,
                 declared: Tuple[str, ...] = ()) -> None:
        self.name = name
        self.version = version
        self.license = license_
        self.license_files = license_files
        self.home = home
        self.dist_info = dist_info
        # Every declared license source (expression / License field /
        # classifiers); restrictive judging reads all of them, the
        # displayed short form alone must not mask a second source.
        self.declared = declared or (license_,)


def _parse_headers(text: str) -> Dict[str, List[str]]:
    """解析 METADATA 头部（支持重复字段），值里的换行按 RFC 822 续行处理。

    字段名大小写不敏感（RFC 822）：``license-expression: GPL``
    与 ``License-Expression: MIT`` 是同一字段的重复声明，绝不
    能靠大小写遮盖第二行。键形状不合法即中止，不静默忽略。
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    headers: Dict[str, List[str]] = {}
    current: Optional[str] = None
    total = 0
    for line in text.splitlines():
        if not line.strip():
            if current is not None:
                break
            continue
        if line[:1] in (" ", "\t"):
            if not current:
                raise SystemExit("METADATA 续行无所属字段，声明无法判定")
            headers[current][-1] += " " + line.strip()
            continue
        if ":" not in line:
            raise SystemExit("METADATA 头部行无法判定")
        key, value = line.split(":", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", key):
            raise SystemExit("METADATA 字段名无法判定")
        current = key.casefold()
        headers.setdefault(current, []).append(value.strip())
        total += 1
        if total > 1000:
            raise SystemExit("METADATA 头部条目无界，声明无法判定")
    return headers


def _single(headers: Dict[str, List[str]], key: str) -> Optional[str]:
    values = headers.get(key.casefold()) or []
    if len(values) > 1:
        raise SystemExit(f"METADATA 字段重复，声明无法判定：{key}")
    return values[0] if values else None


def _classifier_tail(classifier: str) -> Optional[str]:
    """License classifier tail, spacing-canonical.

    ``License::...::GPL`` / tab / NBSP spacing is the same
    declaration as the standard ``License :: ... :: GPL``; a
    shadow-spaced restrictive classifier must not be masked by
    a permissive expression beside it (notice-check-e).
    """
    text = "".join(
        " " if ch.isspace() else ch for ch in classifier)
    parts = [part.strip() for part in text.split("::")]
    if len(parts) < 2 or parts[0].casefold() != "license":
        return None
    tail = " ".join(parts[-1].split())
    return tail or None


def _declared_licenses(headers: Dict[str, List[str]]) -> List[str]:
    declared: List[str] = []
    expression = _single(headers, "License-Expression")
    if expression:
        declared.append(expression)
    license_field = _single(headers, "License")
    if license_field:
        declared.append(license_field)
    for classifier in headers.get("classifier") or []:
        tail = _classifier_tail(classifier)
        if tail is not None:
            # Legacy trove bucket (e.g. qrcode BSD): not a declaration
            # when a real source exists; sole source still aborts.
            if tail.casefold() == "other/proprietary license" and declared:
                continue
            declared.append(CLASSIFIER_ALIASES_CI.get(tail.casefold(), tail))
    # A copyright line in License is not a license name; ignore it
    # only when a classifier/expression actually declares the terms
    # and the line itself declares no restrictive terms (a
    # "Copyright ..., licensed under GPL" line must not be dropped).
    if len(declared) > 1:
        declared = [d for d in declared
                    if not " ".join(d.split()).lower().startswith(
                        "copyright")
                    or notice_value.copyright_masks_license(d)]
    # Canonical dedupe + bound: thousands of identical classifiers
    # must not make judging/rendering unbounded.
    seen_declared: set = set()
    unique: List[str] = []
    for entry in declared:
        key = " ".join(entry.split()).casefold()
        if key not in seen_declared:
            seen_declared.add(key)
            unique.append(entry)
    if len(unique) > 64:
        raise SystemExit("许可证声明条目无界，声明无法判定")
    return unique


def _short_license(headers: Dict[str, List[str]]) -> str:
    expression = _single(headers, "License-Expression")
    if expression:
        return expression
    declared = _single(headers, "License")
    if declared and len(declared) <= 80:
        return declared
    for classifier in headers.get("classifier") or []:
        tail = _classifier_tail(classifier)
        if tail is not None:
            return CLASSIFIER_ALIASES_CI.get(tail.casefold(), tail)
    if declared:
        return declared
    return "见随包文本"


def _home_page(headers: Dict[str, List[str]]) -> str:
    preferred = ("homepage", "source", "repository", "documentation")
    candidates: List[Tuple[str, str]] = []
    for entry in headers.get("project-url") or []:
        if "," not in entry:
            continue
        label, url = entry.split(",", 1)
        candidates.append((label.strip().lower(), url.strip()))
    for wanted in preferred:
        for label, url in candidates:
            if label == wanted:
                judged = notice_value.judged_home(url)
                if judged:
                    return judged
    for _label, url in candidates:
        judged = notice_value.judged_home(url)
        if judged:
            return judged
    return notice_value.judged_home(_single(headers, "Home-page") or "")


def _is_real_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() \
        and 0 < path.stat().st_size <= 10_000_000


def _license_files(dist_info: Path, site_packages: Path) -> List[str]:
    found: List[str] = []
    licenses_dir = dist_info / "licenses"
    if licenses_dir.is_dir() and not licenses_dir.is_symlink():
        entries = list(islice(licenses_dir.rglob("*"), 1001))
        if len(entries) > 1000:
            raise SystemExit("许可证文本条目无界，声明无法判定")
        entries.sort()
        for entry in entries:
            if entry.is_symlink():
                continue
            if _is_real_file(entry):
                found.append(entry.relative_to(site_packages).as_posix())
    if not found:
        for entry in sorted(dist_info.iterdir()):
            if _is_real_file(entry) and LICENSE_NAME_PATTERN.match(entry.name):
                found.append(entry.relative_to(site_packages).as_posix())
    return found


def collect(site_packages: Path) -> List[Distribution]:
    if not site_packages.is_dir() or site_packages.is_symlink():
        raise SystemExit("找不到 site-packages（或为符号链接）")
    entries = list(islice(site_packages.iterdir(), 10001))
    if len(entries) > 10000:
        raise SystemExit("site-packages 条目无界，声明无法判定")
    entries.sort()
    items: List[Distribution] = []
    seen: set = set()
    for dist_info in entries:
        if dist_info.name.endswith(".egg-info"):
            raise SystemExit("site-packages 含 egg-info，声明无法判定")
        if not dist_info.name.endswith(".dist-info"):
            continue
        if not dist_info.is_dir() or dist_info.is_symlink():
            raise SystemExit("dist-info 不是真实目录，声明无法判定")
        metadata = dist_info / "METADATA"
        if not _is_real_file(metadata) \
                or metadata.stat().st_size > 1_000_000:
            raise SystemExit("dist-info 缺 METADATA，声明无法判定")
        try:
            text = metadata.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            raise SystemExit("METADATA 无法读取，声明无法判定") from None
        headers = _parse_headers(text)
        name = notice_value.judged_name(_single(headers, "Name"))
        version = notice_value.judged_version(_single(headers, "Version"))
        if name is None or version is None:
            raise SystemExit("METADATA 名称/版本无法判定")
        if notice_value.norm_name(name) == "jarvis-ai-os":
            continue  # 本产品自身（pyproject 唯一名），非第三方
        # The dist-info dirname is part of the installed identity:
        # a directory claiming another name/version than its
        # METADATA is a shadow row in the notices table.
        dirname_key = _normalize(
            dist_info.name[: -len(".dist-info")])
        if dirname_key != _normalize(name) + "-" + _normalize(version):
            raise SystemExit(
                "dist-info 目录名与 METADATA 不一致，声明无法判定")
        key = notice_value.norm_name(name)
        if key in seen:
            raise SystemExit("同名发行包重复，声明无法判定")
        seen.add(key)
        license_files = _license_files(dist_info, site_packages)
        home = _home_page(headers)
        declared = _declared_licenses(headers)
        override = LICENSE_OVERRIDES.get(name.lower())
        if override:
            license_, extra = override
            extra_path = site_packages / extra
            if _is_real_file(extra_path) and extra not in license_files:
                license_files.insert(0, extra)
            declared = [license_]
        else:
            license_ = _short_license(headers)
        if notice_value.judged_license(license_) is None:
            raise SystemExit("METADATA 许可证无法判定")
        items.append(Distribution(
            name=name,
            version=version,
            license_=license_,
            license_files=license_files,
            home=home,
            dist_info=dist_info.name,
            declared=tuple(declared) or (license_,),
        ))
    items.sort(key=lambda item: item.name.lower())
    return items


def _cell(value: str) -> str:
    judged = notice_value.judged_license(value)
    if judged is None:
        raise SystemExit("声明表格单元格无法判定")
    return judged


def _license_cell(dist: Distribution) -> str:
    if not dist.license_files:
        return "见随包文本"
    for path in dist.license_files:
        if notice_value.judged_license(path) is None or " " in path:
            raise SystemExit("许可证文本路径无法判定")
    shown = dist.license_files[:3]
    text = "<br>".join(f"`{path}`" for path in shown)
    if len(dist.license_files) > len(shown):
        text += f" 等 {len(dist.license_files)} 个"
    return text


def render_table(items: Iterable[Distribution]) -> str:
    lines = [
        "| # | 名称 | 版本 | 许可证（声明） | 许可证文本随包位置 | 来源链接 | 状态 |",
        "|---|---|---|---|---|---|---|",
    ]
    for index, dist in enumerate(items, 1):
        if notice_value.judged_name(dist.name) is None \
                or notice_value.judged_version(dist.version) is None \
                or (dist.home and not notice_value.judged_home(dist.home)):
            raise SystemExit("声明表格行无法判定")
        status = "已验证" if dist.license_files else "未找到随包文本"
        lines.append(
            "| {index} | {name} | {version} | {license} | {files} | {home} | {status} |".format(
                index=index,
                name=_cell(dist.name),
                version=_cell(dist.version),
                license=_cell(dist.license),
                files=_license_cell(dist),
                home=dist.home or "（元数据未提供）",
                status=status,
            )
        )
    return "\n".join(lines)


def _normalize(name: str) -> str:
    """PEP 503 名称归一：大小写不敏感，``-``/``_``/``.`` 等价。

    METADATA 里的 ``Name`` 与 requirements.txt 的写法并不总是一致
    （``pydantic_core`` vs ``pydantic-core``、``docstring_parser`` vs
    ``docstring-parser``）。不归一会把已锁定的包误报成“未在 requirements.txt
    单列”，清单看起来就像又漂了一遍。
    """
    return re.sub(r"[-_.]+", "-", name).strip().lower()


def _requirements_pins() -> Dict[str, str]:
    if not REQUIREMENTS_FILE.is_file() or REQUIREMENTS_FILE.is_symlink():
        raise SystemExit("requirements.txt 缺失，版本口径无法判定")
    try:
        return notice_value.judged_pins(
            REQUIREMENTS_FILE.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        raise SystemExit("requirements.txt 钉版无法判定") from None


def render_version_note(items: List[Distribution]) -> str:
    """第 5 节第 7 条：requirements.txt 与随包实装版本的差异（现算）。"""
    pins = _requirements_pins()
    mismatches = [
        f"{dist.name}（锁 {pins[_normalize(dist.name)]} / 实装 {dist.version}）"
        for dist in items
        if _normalize(dist.name) in pins
        and pins[_normalize(dist.name)] != dist.version
    ]
    unpinned = [dist.name for dist in items if _normalize(dist.name) not in pins]
    if not mismatches:
        note = "requirements.txt 与随包实装版本一致。"
    else:
        note = (
            "requirements.txt 与随包实装版本的差异（以随包实装为准）："
            + "、".join(mismatches) + "。"
        )
    if unpinned:
        shown = "、".join(unpinned[:8])
        more = f" 等 {len(unpinned)} 个" if len(unpinned) > 8 else ""
        note += (
            f"\n   另有 {len(unpinned)} 个随包包未在 requirements.txt 里单列"
            f"（多为传递依赖）：{shown}{more}。"
        )
    return note + "\n   本清单由构建过程从 payload 的 *.dist-info 现场生成，不需要人工比对。"


def _restrictive_hits(items: List[Distribution]) -> List[str]:
    hits: List[str] = []
    for dist in items:
        if any(notice_value.restrictive_license(declared)
               for declared in dist.declared):
            hits.append(f"{dist.name} {dist.version}（{dist.license}）")
    return hits


def _runtime_component_count(template: str) -> int:
    """第 3 节表格的行数 —— 与模板同源，避免手写计数再次漂移。"""
    parts = template.split("## 3.", 1)
    if len(parts) != 2 or "## 4." not in parts[1]:
        raise SystemExit("模板缺少第 3/4 节，声明无法判定")
    section = parts[1].split("## 4.", 1)[0]
    return sum(1 for line in section.splitlines() if re.match(r"^\|\s*\d+\s*\|", line))


def render_restrictive_statement(items: List[Distribution]) -> str:
    """如实描述：顶层 0 个；嵌入层 N 个 LGPL。"""
    hits = _restrictive_hits(items)
    if hits:
        raise SystemExit("检测到限制性许可证，构建中止：" + "、".join(hits))
    names = "、".join(EMBEDDED_LGPL_COMPONENTS)
    return (
        "顶层（Python 发行包）0 个；嵌入层（runtime/ 与 licenses/ 覆盖的二进制/子包）"
        f"{len(EMBEDDED_LGPL_COMPONENTS)} 个 LGPL-2.1（{names}）。二者均已附 "
        "LGPL-2.1 全文，并给出源码与可重链接方案（见第 3.1 节）；构建脚本在顶层"
        "检出 AGPL/GPL/LGPL/SSPL/Elastic-2.0/BSL/OpenRAIL/CC-BY-NC 时直接中止。"
    )


def _validate(text: str, app_dir: Path, items: List[Distribution]) -> None:
    """生成后的自检：清单 ↔ 实装 ↔ 许可证文本必须三方一致。"""
    problems: List[str] = []
    if "{{" in text or "}}" in text:
        problems.append("模板仍有未替换的占位符")
    seen_inodes: set = set()
    for name in REQUIRED_LICENSE_FILES:
        path = app_dir / "licenses" / name
        if not path.is_file() or path.is_symlink():
            problems.append(f"缺少许可证文本：licenses/{name}")
        elif path.stat().st_size < REQUIRED_LICENSE_MIN_BYTES:
            problems.append(
                f"许可证文本过短（{path.stat().st_size} 字节）：licenses/{name}"
            )
        else:
            stat = path.stat()
            inode = (stat.st_dev, stat.st_ino)
            if inode in seen_inodes:
                problems.append(f"许可证文本重复同一文件：licenses/{name}")
            seen_inodes.add(inode)
    for dist in items:
        if not dist.license_files:
            problems.append(f"发行包无随包许可证文本：{dist.name} {dist.version}")
    for marker in EMBEDDED_MARKERS:
        if marker not in text:
            problems.append(f"声明中缺少嵌入组件标记：{marker}")
    for marker in PORTED_UPSTREAM_MARKERS:
        if marker not in text:
            problems.append(f"声明中缺少五家上游移植标记：{marker}")
    for marker in DUAL_ENGINE_MARKERS:
        if marker not in text:
            problems.append(f"声明中缺少双引擎随包标记：{marker}")
    if problems:
        raise SystemExit("第三方许可声明校验失败：\n  - " + "\n  - ".join(problems))


def render(app_dir: Path) -> str:
    if not _is_real_file(TEMPLATE_FILE) \
            or TEMPLATE_FILE.stat().st_size > 4_000_000:
        raise SystemExit("声明模板缺失或无界")
    template = TEMPLATE_FILE.read_text(encoding="utf-8")
    site_packages = app_dir / "runtime" / "Lib" / "site-packages"
    items = collect(site_packages)
    if not items:
        raise SystemExit(f"{site_packages} 下没有找到任何 *.dist-info")
    text = (
        template.replace("{{PACKAGE_COUNT}}", str(len(items)))
        .replace("{{PACKAGE_TABLE}}", render_table(items))
        .replace("{{VERSION_NOTE}}", render_version_note(items))
        .replace("{{RUNTIME_COMPONENT_COUNT}}", str(_runtime_component_count(template)))
        .replace("{{RESTRICTIVE_STATEMENT}}", render_restrictive_statement(items))
    )
    _validate(text, app_dir, items)
    return text


def write(app_dir: Path, out: Optional[Path] = None) -> Path:
    text = render(app_dir)
    target = out or (app_dir / "THIRD-PARTY-NOTICES.txt")
    atomic_write_text(target, text)
    return target


def check(app_dir: Path, path: Path) -> int:
    expected = render(app_dir)
    if path.is_file() and not path.is_symlink() \
            and path.stat().st_size <= 16_000_000:
        try:
            actual = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            actual = ""
    else:
        actual = ""
    if actual == expected:
        print(f"[ok] {path} 与 payload 实装一致")
        return 0
    expected_lines = expected.splitlines()
    actual_lines = actual.splitlines()
    for number, (left, right) in enumerate(zip(expected_lines, actual_lines), 1):
        if left != right:
            # 行内容可能含元数据原文，只报行号不回吐。
            print(f"[FAIL] 第 {number} 行不一致")
            break
    else:
        print(
            f"[FAIL] 行数不一致：期望 {len(expected_lines)} 行，实际 {len(actual_lines)} 行"
        )
    return 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="按 payload 实装内容生成第三方许可声明")
    parser.add_argument("--app", required=True, help="payload 的程序目录（含 runtime/）")
    parser.add_argument("--out", help="输出路径（默认 <app>/THIRD-PARTY-NOTICES.txt）")
    parser.add_argument("--check", help="只校验：把该文件与现场生成结果比对")
    parser.add_argument("--stdout", action="store_true", help="打印生成结果，不写文件")
    args = parser.parse_args(argv)

    app_dir = Path(args.app).expanduser().resolve()
    if args.stdout:
        sys.stdout.write(render(app_dir))
        return 0
    if args.check:
        return check(app_dir, Path(args.check).expanduser().resolve())
    target = write(app_dir, Path(args.out).expanduser().resolve() if args.out else None)
    print(f"[ok] 已生成第三方许可声明：{target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
