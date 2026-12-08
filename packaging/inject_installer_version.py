"""版本号注入：把唯一真源写进安装器 staging 副本。

单一来源：``src/version.py`` 的 ``APP_VERSION``（``pyproject.toml`` 只是构建
元数据的镜像，见 ``tests/test_version_consistency.py``）。

为什么需要这个脚本：``installer/jarvis-setup.nsi`` 与根目录 ``Install-Jarvis.ps1``
走手工分发路径（makensis 直编 / zip 解压安装），没有任何构建脚本经过它们；
此前两处各写死一个 "0.8.0"，与真源 0.6.0 漂移后无人发现。本脚本是这两处
唯一的打包时注入点：

* NSI：只替换顶端唯一的 ``!define VERSION "..."`` 行，其余版本字串全部用
  ``${VERSION}`` 派生（``VIProductVersion`` 用 ``"${VERSION}.0"``）。
* PS1：``$Version`` 不再由本脚本注入——安装时直接读随包 ``src/version.py``
  （payload 恒含 ``src/``），读不到即明确失败；本脚本只盖章构建溯源三项
  ``__REBUILD_HEAD__`` / ``__PACKAGING_HEAD__`` / ``__BUILT_AT__`` 占位。

用法（只写 staging 副本，绝不改写仓库源文件）：
    python packaging/inject_installer_version.py --out-dir <staging>
    python packaging/inject_installer_version.py --check   # 只核对仓库源文件
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

VERSION_RE = re.compile(r'^APP_VERSION\s*=\s*"([^"]+)"', re.M)
NSI_DEFINE_RE = re.compile(r'(!define VERSION ")[^"]*(")', re.M)
VERSION_LITERAL_RE = re.compile(r"\d+\.\d+\.\d+")
PS1_VERSION_LITERAL_RE = re.compile(r'\$Version\s*=\s*"[^"]+"')
PS1_PLACEHOLDERS = ("__REBUILD_HEAD__", "__PACKAGING_HEAD__", "__BUILT_AT__")


def read_app_version(repo_root: Path = REPO_ROOT) -> str:
    """版本号唯一真源：``src/version.py`` 的 ``APP_VERSION``。读不到就明确失败。"""
    path = repo_root / "src" / "version.py"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"找不到版本号唯一真源：{path}") from exc
    match = VERSION_RE.search(text)
    if not match:
        raise SystemExit(f"无法从 {path} 解析 APP_VERSION（版本号唯一真源缺失）")
    return match.group(1)


def repo_head(repo_root: Path = REPO_ROOT) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True, timeout=30,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise SystemExit(f"无法取 git HEAD（构建溯源盖章失败）：{exc}") from exc
    return out.stdout.strip()


def _non_comment_lines(text: str, marker: str) -> list[str]:
    return [
        line for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith(marker)
    ]


def check_nsi(text: str, version: str) -> list[str]:
    """核对 NSI：除顶端注入点外无任何写死的版本号。"""
    hits: list[str] = []
    defines = NSI_DEFINE_RE.findall(text)
    if len(defines) != 1:
        hits.append(f"NSI 的 !define VERSION 声明须恰好 1 处，实为 {len(defines)} 处")
    elif f'!define VERSION "{version}"' not in text:
        hits.append(f"NSI 的 !define VERSION 与真源不一致（真源 {version}）")
    for line in _non_comment_lines(text, ";"):
        if "!define VERSION" in line:
            continue
        if VERSION_LITERAL_RE.search(line):
            hits.append(f"NSI 非注释行仍有写死版本号：{line.strip()}")
        if "dist/Jarvis-" in line and "dist/Jarvis-${VERSION}" not in line:
            hits.append(f"NSI 解压/图标路径未用 ${{VERSION}} 派生：{line.strip()}")
    return hits


def check_ps1(text: str) -> list[str]:
    """核对 PS1：无写死版本号、无写死溯源值，版本在安装时读真源。"""
    hits: list[str] = []
    if PS1_VERSION_LITERAL_RE.search(text):
        hits.append("PS1 仍有 $Version = \"x.y.z\" 写死版本号")
    if "src\\version.py" not in text or "APP_VERSION" not in text:
        hits.append("PS1 未从随包 src/version.py 读 APP_VERSION")
    for holder in PS1_PLACEHOLDERS:
        if text.count(holder) != 1:
            hits.append(f"PS1 的 {holder} 占位须恰好 1 处，实为 {text.count(holder)} 处")
    for line in _non_comment_lines(text, "#"):
        if VERSION_LITERAL_RE.search(line):
            hits.append(f"PS1 非注释行仍有写死版本号：{line.strip()}")
    return hits


def inject_nsi(text: str, version: str) -> str:
    """替换 NSI 顶端唯一的 ``!define VERSION`` 行，并复核全文件无残留写死值。"""
    new_text, count = NSI_DEFINE_RE.subn(rf"\g<1>{version}\g<2>", text, count=1)
    if count != 1:
        raise SystemExit("NSI 注入失败：!define VERSION 声明不是恰好 1 处")
    problems = check_nsi(new_text, version)
    if problems:
        raise SystemExit("NSI 注入后复核未通过：\n  - " + "\n  - ".join(problems))
    return new_text


def inject_ps1(
    text: str, *, rebuild_head: str, packaging_head: str, built_at: str,
) -> str:
    """盖章 PS1 的构建溯源三项占位，并复核无残留占位与写死版本号。"""
    values = {
        "__REBUILD_HEAD__": rebuild_head,
        "__PACKAGING_HEAD__": packaging_head,
        "__BUILT_AT__": built_at,
    }
    new_text = text
    for holder, value in values.items():
        if new_text.count(holder) != 1:
            raise SystemExit(f"PS1 注入失败：{holder} 占位不是恰好 1 处")
        new_text = new_text.replace(holder, value)
    problems = check_ps1(new_text)
    # 盖章后占位已消失，check_ps1 的占位计数会报 3 项——那是注入后的预期状态，
    # 只保留“写死版本号”类问题。
    problems = [p for p in problems if "占位" not in p]
    if problems:
        raise SystemExit("PS1 注入后复核未通过：\n  - " + "\n  - ".join(problems))
    return new_text


def check_repo(repo_root: Path = REPO_ROOT) -> list[str]:
    """只核对仓库源文件（供测试与 CI 调用，不写任何文件）。"""
    version = read_app_version(repo_root)
    problems: list[str] = []
    nsi = repo_root / "installer" / "jarvis-setup.nsi"
    ps1 = repo_root / "Install-Jarvis.ps1"
    for path in (nsi, ps1):
        if not path.is_file():
            problems.append(f"文件缺失：{path}")
    if problems:
        return problems
    problems += [f"installer/jarvis-setup.nsi: {p}" for p in check_nsi(nsi.read_text(encoding="utf-8"), version)]
    problems += [f"Install-Jarvis.ps1: {p}" for p in check_ps1(ps1.read_text(encoding="utf-8-sig"))]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把版本号唯一真源注入安装器 staging 副本")
    parser.add_argument("--repo-root", default=str(REPO_ROOT), help="仓库根（默认本文件所在仓库）")
    parser.add_argument("--out-dir", default="", help="staging 输出目录（写 NSI/PS1 副本）")
    parser.add_argument("--check", action="store_true", help="只核对仓库源文件，不写文件")
    parser.add_argument("--rebuild-head", default="", help="构建溯源 rebuild_head（默认当前 git HEAD 短哈希）")
    parser.add_argument("--packaging-head", default="", help="构建溯源 packaging_head（默认当前 git HEAD 短哈希）")
    parser.add_argument("--built-at", default="", help="构建溯源 built_at（默认当日 UTC，YYYY-MM-DD）")
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root).resolve()

    if args.check:
        problems = check_repo(repo_root)
        if problems:
            print("安装器版本注入核对未通过：", file=sys.stderr)
            for item in problems:
                print(f"  - {item}", file=sys.stderr)
            return 1
        print(f"安装器版本注入核对通过：真源 {read_app_version(repo_root)}")
        return 0

    if not args.out_dir:
        parser.error("--out-dir 与 --check 二选一必填")
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    version = read_app_version(repo_root)
    # git HEAD 只在未显式传头时才取：测试用 tmp 树不是 git 仓库，不应因此失败。
    rebuild_head = args.rebuild_head or repo_head(repo_root)
    packaging_head = args.packaging_head or repo_head(repo_root)
    built_at = args.built_at or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    nsi_src = repo_root / "installer" / "jarvis-setup.nsi"
    ps1_src = repo_root / "Install-Jarvis.ps1"
    nsi_out = out_dir / "jarvis-setup.nsi"
    ps1_out = out_dir / "Install-Jarvis.ps1"
    nsi_out.write_text(
        inject_nsi(nsi_src.read_text(encoding="utf-8"), version), encoding="utf-8",
    )
    ps1_out.write_text(
        inject_ps1(
            ps1_src.read_text(encoding="utf-8-sig"),
            rebuild_head=rebuild_head, packaging_head=packaging_head, built_at=built_at,
        ),
        encoding="utf-8-sig",
    )
    print(f"安装器 staging 已注入：版本 {version} / rebuild {rebuild_head} / packaging {packaging_head} / {built_at}")
    print(f"  NSI -> {nsi_out}")
    print(f"  PS1 -> {ps1_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
