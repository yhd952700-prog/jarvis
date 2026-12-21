"""构建期品牌字面硬门禁。

任何会进入安装包的品牌文本，只要出现旧主名、错字、死域名或旧版本号，
就在这里直接失败——不靠人眼，也不等测试事后发现。

用法::

    python packaging/brand_guard.py --payload dist/payload/app \
        --iss dist/installer/build/jarvis.iss

退出码 0 表示通过；1 表示有违规项（逐条打印）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from fnmatch import fnmatch
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

#: 仓库内参与品牌门禁的文本（历史文档/证据不参与，避免把真实历史改成假历史）。
REPO_SURFACES = (
    "LICENSE",
    "installer/jarvis.iss",
    "installer/jarvis-setup.nsi",
    "Install-Jarvis.ps1",
    "installer/assets/BEFORE-INSTALL.txt",
    "packaging/third-party-notices.template.txt",
    "pyproject.toml",
    "openapi.yaml",
    "src/gateway/main.py",
    "src/desktop/about.py",
    "src/gateway/diagnostic_bundle.py",
)

#: payload 内逐字核对的固定产物（相对 app 根目录）。
#: BEFORE-INSTALL.txt 不在 payload 里，由安装器从 installer/assets 直接复制，
#: 因此只在 REPO_SURFACES 校验。
#: 前端固定面以 ui2-workbench 为唯一必备（console 退役步3，第十六批片B）：
#: 此前只硬要求旧 console 三件，步1 删除落定后 ui2 齐全的 payload 也被
#: 品牌门挡下，且 ui2 三件不在固定核对面。ui2 文件无主名 lockup 字面
#: （实测），只查禁词/版本，不硬造 lockup 要求。
PAYLOAD_SURFACES = (
    "START-HERE.txt",
    "THIRD-PARTY-NOTICES.txt",
    "ui2-workbench/index.html",
    "ui2-workbench/manifest.webmanifest",
    "ui2-workbench/sw.js",
)

#: 旧 console 回滚面固定产物：在位才逐字核对（lockup 照查），缺失不算
#: 违规——删除批随树一并移除本表，防回滚包品牌字面无人核。
LEGACY_PAYLOAD_SURFACES = (
    "console/index.html",
    "console/manifest.webmanifest",
    "console/sw.js",
)

#: payload 全量扫描时跳过的子树：第三方运行时、二进制资源，不含自家品牌字面。
PAYLOAD_SKIP_DIRS = ("runtime", "assets", "node_modules")

#: 只读这些后缀的文本；其余按二进制跳过，避免误读图片/模型文件。
PAYLOAD_TEXT_SUFFIXES = (
    ".py", ".txt", ".md", ".yaml", ".yml", ".json", ".html", ".js", ".mjs",
    ".css", ".bat", ".cmd", ".ps1", ".toml", ".ini", ".cfg", ".iss",
    ".ts", ".tsx", ".jsx", ".webmanifest", ".map", ".svg", ".env",
)

#: 旧主名、错字、死域名。出现在任何受检文本里都直接失败。
#: 注意：这里必须列旧名（LIUHAO X / 鎏灏 X / api.liuhao-ai-os.com），
#: 门禁的职责是拦旧名；新品牌本无 X，绝不能把新名列进来——机械改名
#: 曾把这张表改反（禁新名、放旧名），已按主线裁定恢复原值。
FORBIDDEN = (
    "LIUHAO X",
    "鎏灏 X",
    "镭灏",
    "api.liuhao-ai-os.com",
)

#: 仓库全量品牌扫描的目录：安装器、文档、前端、后端、打包脚本。
#: ui2-clean/frontend 为现行前端作者源（第十六批片B 补扫，此前只扫
#: console-src 旧源码，ui2 禁词无人扫）；console-src 保留至删树批。
REPO_SCAN_DIRS = (
    "installer",
    "docs",
    "console-src",
    "ui2-clean",
    "frontend",
    "src",
    "packaging",
)

#: 仓库扫描跳过：构建产物、依赖、缓存。
REPO_SKIP_PARTS = ("node_modules", "dist", "__pycache__", ".venv", ".git", "dist-mid")

#: 仓库扫描的**显式允许清单**：每一项都必须给出理由，否则就应改名而不是放行。
#: 目录以 ``/`` 结尾按前缀匹配，其余按 glob 匹配。
REPO_ALLOW = (
    ("docs/BRAND-CANON.md", "规范自身必须列出禁用写法，才能被引用和测试"),
    ("docs/archive/", "历史归档：保留当时原文，改写会破坏证据"),
    ("docs/spec/", "规范/框架原始定义（含 v3.0 历史命名），作为迁移与审计证据保留"),
    ("docs/architecture/", "架构基线与既有代码审计原件，属于历史事实"),
    ("docs/operations/", "运维 runbook 历史记录，保留原样"),
    ("docs/product/", "产品 PRD 历史版本，保留原样"),
    ("docs/roadmap/", "路线图历史记录，保留原样"),
    ("docs/l10k/", "测试设计历史记录，保留原样"),
    ("docs/decisions/", "决策记录：记录当时的决策语境"),
    ("docs/*-20261108.md", "本次审计/冻结的证据快照，按日期封存"),
    ("docs/CODEX-CONTRACT.md", "与外部 Codex 的契约原文，单方面改会失真"),
    ("docs/REPO-LINE-CLOSURE.md", "仓库线收口记录原文，属于历史事实"),
    ("docs/ARCHITECTURE.md", "现行架构文档中的“曾用名/历史代号”说明段"),
    ("packaging/brand_guard.py", "禁用词表实现本身必须包含这些字面"),
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def brand_lockup() -> str:
    data = json.loads(_read(REPO_ROOT / "src" / "brand.json"))
    return f"{data['name_en']} · {data['name_zh']}"


def app_version() -> str:
    text = _read(REPO_ROOT / "src" / "version.py")
    match = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if not match:
        raise SystemExit("无法从 src/version.py 读取 APP_VERSION")
    return match.group(1)


def _forbidden_hits(rel: str, text: str) -> list[str]:
    """逐行定位禁止项，输出 ``文件:行号``，方便直接跳到现场改。"""
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for item in FORBIDDEN:
            if item in line:
                hits.append(f"{rel}:{lineno}: 出现禁止项 {item!r}")
    return hits


#: 三个版本字段的适用文件（fail-closed 范围，依据 scan() 调用点实查）：
#: openapi.yaml 的 /docs version、installer/jarvis.iss 的 AppVersion、
#: src/gateway/main.py 的 FastAPI version=。适用文件内字段缺失/重复/错值
#: 一律拦截；普通文件不要求字段存在，但出现错值仍拦截，避免误伤。
_VERSION_FIELD_FILES = {
    "docs": ("openapi.yaml",),
    "iss": ("installer/jarvis.iss", "jarvis.iss"),
    "fastapi": ("src/gateway/main.py",),
}


def _field_required(rel: str, kind: str) -> bool:
    rel_posix = rel.replace("\\", "/")
    return any(
        rel_posix == name or rel_posix.endswith("/" + name)
        for name in _VERSION_FIELD_FILES[kind]
    )


def _check_version_field(
    rel: str,
    values: list[str],
    label: str,
    current: str,
    *,
    required: bool,
) -> list[str]:
    """版本字段 fail-closed：适用文件缺失/重复/任一错值都拦截。"""
    hits: list[str] = []
    if required and not values:
        hits.append(f"{rel}: {label} 版本字段缺失（fail-closed）")
    if required and len(values) > 1:
        hits.append(f"{rel}: {label} 版本字段重复 {len(values)} 处（fail-closed）")
    for value in values:
        if value != current:
            hits.append(f"{rel}: {label} 版本 {value} != {current}")
    return hits


def _check_forbidden(rel: str, text: str, version: str | None = None) -> list[str]:
    hits = _forbidden_hits(rel, text)
    # 版本字段只认当前 APP_VERSION：合法当前版本通过，写死旧/错版本拦截。
    # 只按“版本字段”查，避免把依赖下限误判成版本号。
    # 三字段 fail-closed：适用文件内缺失/重复/错值均拦截（见 _VERSION_FIELD_FILES）。
    current = version if version is not None else app_version()
    hits += _check_version_field(
        rel,
        re.findall(r"(?m)^  version:\s*(\S+)\s*$", text),
        "/docs",
        current,
        required=_field_required(rel, "docs"),
    )
    hits += _check_version_field(
        rel,
        re.findall(r'#define AppVersion "([^"]+)"', text),
        "安装器",
        current,
        required=_field_required(rel, "iss"),
    )
    # FastAPI version= 可为字面量或 APP_VERSION 引用（现行 main.py 为后者）；
    # 引用视为当前版本，字面量须等于当前版本，其余表达式按错值拦截。
    # Only Python sources can carry a FastAPI version= field; bundled
    # JS in ui2-workbench/index.html contains e.g. React
    # version="18.3.1", which is not a Jarvis version field
    # (2026-12-21 windows runner payload build false positive).
    fastapi_values = [
        current if value == "APP_VERSION" else value
        for value in re.findall(r'(?<![\w-])version="([^"]+)"|(?<![\w-])version\s*=\s*(APP_VERSION)\b', text)
        for value in [value[0] or value[1]]
    ] if rel.replace("\\", "/").endswith(".py") else []
    # version= 后跟其他表达式（变量/调用）：仅适用文件内计入字段数并按
    # 错值拦截；普通文件此类写法常见（如 about.py），不误伤。
    if _field_required(rel, "fastapi"):
        fastapi_values += [
            expr
            for expr in re.findall(r"(?<![\w-])version\s*=\s*([A-Za-z_][\w.]*)", text)
            if expr != "APP_VERSION"
        ]
    hits += _check_version_field(
        rel,
        fastapi_values,
        "FastAPI",
        current,
        required=_field_required(rel, "fastapi"),
    )
    return hits


def _iter_payload_text(payload: Path):
    """遍历 payload 里需要逐字核对的自有文本（跳过第三方运行时与二进制）。"""
    for path in sorted(payload.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(payload)
        if any(part in PAYLOAD_SKIP_DIRS for part in rel.parts[:-1]):
            continue
        if ".egg-info" in rel.parts:
            continue
        if path.suffix.lower() not in PAYLOAD_TEXT_SUFFIXES:
            continue
        yield rel.as_posix(), path


def _repo_allowed(rel: str) -> bool:
    for pattern, _reason in REPO_ALLOW:
        if pattern.endswith("/"):
            if rel.startswith(pattern):
                return True
        elif fnmatch(rel, pattern):
            return True
    return False


def _scan_repo_tree(root: Path) -> list[str]:
    """扫描 REPO_SCAN_DIRS 各目录的全部文本（含 ui2 作者源）。"""
    violations: list[str] = []
    for dirname in REPO_SCAN_DIRS:
        base = root / dirname
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            parts = path.relative_to(root).parts[:-1]
            if any(part in REPO_SKIP_PARTS for part in parts):
                continue
            if path.suffix.lower() not in PAYLOAD_TEXT_SUFFIXES:
                continue
            rel = path.relative_to(root).as_posix()
            if _repo_allowed(rel):
                continue
            violations += _forbidden_hits(rel, _read(path))
    return violations


def _check_lockup(rel: str, text: str, lockup: str) -> list[str]:
    if lockup not in text:
        return [f"{rel}: 未出现主名 {lockup!r}"]
    return []


def _check_version(rel: str, text: str, version: str) -> list[str]:
    hits: list[str] = []
    if rel.endswith((".yaml", ".yml")):
        data = yaml.safe_load(text) or {}
        found = str((data.get("info") or {}).get("version", ""))
        if found != version:
            hits.append(f"{rel}: /docs 版本 {found!r} != {version}")
    hits += _check_version_field(
        rel,
        re.findall(r'#define AppVersion "([^"]+)"', text),
        "安装器",
        version,
        required=_field_required(rel, "iss"),
    )
    match = re.search(r'!define VERSION "([^"]+)"', text)
    if match and match.group(1) != version:
        hits.append(f"{rel}: NSI VERSION {match.group(1)} != {version}")
    if rel.endswith(".ps1"):
        # PS1 的版本号在安装时读随包 src/version.py，绝不能再写死字面量。
        if re.search(r'\$Version\s*=\s*"[^"]+"', text):
            hits.append(f"{rel}: PS1 仍有 $Version = \"x.y.z\" 写死版本号")
        if "src\\version.py" not in text or "APP_VERSION" not in text:
            hits.append(f"{rel}: PS1 未从随包 src/version.py 读 APP_VERSION")
    return hits


def scan(
    payload: Path | None = None,
    iss: Path | None = None,
    *,
    repo_root: Path = REPO_ROOT,
    skip_repo: bool = False,
) -> list[str]:
    lockup = brand_lockup()
    version = app_version()
    violations: list[str] = []

    repo_files = list(REPO_SURFACES)
    if skip_repo:
        repo_files = []
    for rel in repo_files:
        path = repo_root / rel
        if not path.is_file():
            violations.append(f"{rel}: 文件缺失，品牌门禁无法核对")
            continue
        text = _read(path)
        violations += _check_forbidden(rel, text, version)
        if rel == "LICENSE":
            # 开源快照为 MIT（Copyright King Ye），内部树为专有声明（含主名）；
            # 两者任一成立即过，防 LICENSE 被换成无关文本。
            if lockup not in text and not ("MIT License" in text and "King Ye" in text):
                violations.append(f"{rel}: 既无主名 {lockup!r}，也不是 MIT/King Ye 开源许可证")
        if rel in (
            "installer/jarvis.iss",
            "installer/assets/BEFORE-INSTALL.txt",
            "packaging/third-party-notices.template.txt",
            "openapi.yaml",
        ):
            violations += _check_lockup(rel, text, lockup)
        if rel in (
            "installer/jarvis.iss",
            "installer/jarvis-setup.nsi",
            "Install-Jarvis.ps1",
            "openapi.yaml",
        ):
            violations += _check_version(rel, text, version)

    if not skip_repo:
        # 全仓逐行扫描：任何旧主名/错字/死域名都不能留在 installer/docs/前端/后端/打包脚本里。
        violations += _scan_repo_tree(repo_root)

    iss_path = iss or (repo_root / "installer" / "jarvis.iss")
    if iss_path.is_file():
        rel = str(iss_path)
        text = _read(iss_path)
        violations += _check_forbidden(rel, text, version)
        violations += _check_lockup(rel, text, lockup)
        violations += _check_version(rel, text, version)
        if f'#define AppName "{lockup}"' not in text:
            violations.append(f"{rel}: AppName 不等于 {lockup!r}")

    if payload is not None:
        checked: set[str] = set()
        for rel in PAYLOAD_SURFACES:
            path = payload / rel
            if not path.is_file():
                violations.append(f"{rel}: payload 产物缺失，品牌门禁无法核对")
                continue
            text = _read(path)
            checked.add(rel)
            violations += _check_forbidden(rel, text, version)
            if rel in (
                "START-HERE.txt",
                "THIRD-PARTY-NOTICES.txt",
            ):
                violations += _check_lockup(rel, text, lockup)
        # 旧 console 回滚面：在位才核对（含 lockup），缺失不违规。
        for rel in LEGACY_PAYLOAD_SURFACES:
            path = payload / rel
            if not path.is_file():
                continue
            text = _read(path)
            checked.add(rel)
            violations += _check_forbidden(rel, text, version)
            if rel in (
                "console/index.html",
                "console/manifest.webmanifest",
            ):
                violations += _check_lockup(rel, text, lockup)
        # 全量逐字扫描：旧主名/错字/死域名不允许藏在任何自有文本里。
        # 版本号只对固定产物按字段核对当前 APP_VERSION，避免把工具 schema 版本误判成产品版本。
        for rel, path in _iter_payload_text(payload):
            if rel in checked:
                continue
            violations += _forbidden_hits(rel, _read(path))

    pyproject = repo_root / "pyproject.toml"
    if not skip_repo and pyproject.is_file():
        project_version = tomllib.loads(_read(pyproject))["project"]["version"]
        if project_version != version:
            violations.append(
                f"pyproject.toml: version {project_version} != src/version.py {version}"
            )

    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="品牌字面构建期硬门禁")
    parser.add_argument("--payload", default="", help="payload 的 app 根目录")
    parser.add_argument("--iss", default="", help="本次实际编译的 jarvis.iss 副本")
    parser.add_argument("--skip-repo", action="store_true", help="只查 payload（自测用）")
    args = parser.parse_args(argv)

    violations = scan(
        Path(args.payload).resolve() if args.payload else None,
        Path(args.iss).resolve() if args.iss else None,
        skip_repo=args.skip_repo,
    )
    if violations:
        print("品牌字面门禁未通过：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"品牌字面门禁通过：{brand_lockup()} / {app_version()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
