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
  ``__REBUILD_HEAD__`` / ``__PACKAGING_HEAD__`` / ``__BUILT_AT__`` 占位，
  以及可选的升级信任锚 ``__UPGRADE_PUBLIC_KEY__`` /
  ``__UPGRADE_MANIFEST_URL__``（第二十六批 C：zip/NSI 面与 ISS
  -UpgradePublicKey/-UpgradeManifestUrl 同口径，成对注入才随装写入
  HKCU\\Environment；不注入则盖章为空、安装时不写占位），以及可选的
  构建备份根（第五十一批 C：与 ISS -UpgradeBackupRoot 宏同口径，
  不注入则盖章为空、安装时按数据盘推导）。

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
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from src.common import installer_value  # noqa: E402

VERSION_RE = re.compile(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', re.M)
NSI_DEFINE_RE = re.compile(r'(!define VERSION ")[^"]*(")', re.M)
VERSION_LITERAL_RE = re.compile(r"\d+\.\d+\.\d+")
PS1_VERSION_LITERAL_RE = re.compile(r'\$Version\s*=\s*"[^"]+"')
PS1_PLACEHOLDERS = (
    "__REBUILD_HEAD__", "__PACKAGING_HEAD__", "__BUILT_AT__",
    "__UPGRADE_PUBLIC_KEY__", "__UPGRADE_MANIFEST_URL__",
    "__UPGRADE_BACKUP_ROOT__",
)
UPGRADE_PUBLIC_KEY_RE = re.compile(r"^[A-Za-z0-9+/=_-]+$")


def read_app_version(repo_root: Path = REPO_ROOT) -> str:
    """版本号唯一真源：``src/version.py`` 的 ``APP_VERSION``。读不到就明确失败。"""
    path = repo_root / "src" / "version.py"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"找不到版本号唯一真源：{path}") from exc
    matches = VERSION_RE.findall(text)
    if len(matches) != 1 or installer_value.judged_version(matches[0]) is None:
        raise SystemExit(f"无法从 {path} 解析 APP_VERSION（版本号唯一真源缺失）")
    return matches[0]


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
    if installer_value.judged_version(version) is None:
        raise SystemExit("NSI 注入失败：版本号形态不合法")
    new_text, count = NSI_DEFINE_RE.subn(rf"\g<1>{version}\g<2>", text, count=1)
    if count != 1:
        raise SystemExit("NSI 注入失败：!define VERSION 声明不是恰好 1 处")
    problems = check_nsi(new_text, version)
    if problems:
        raise SystemExit("NSI 注入后复核未通过：\n  - " + "\n  - ".join(problems))
    return new_text


def validate_upgrade_trust(public_key: str, manifest_url: str) -> None:
    """升级信任锚成对校验（与 build_windows_installer.ps1 同口径）。

    只给一个、清单地址非 https、公钥含空白/引号或非 base64 字符集，
    一律拒绝盖章——绝不把半套或必然失效的信任配置随包下发。
    """
    if bool(public_key) != bool(manifest_url):
        raise SystemExit(
            "升级信任锚必须成对注入：--upgrade-public-key 与 "
            "--upgrade-manifest-url 要么都给、要么都不给"
        )
    if not public_key:
        return
    if installer_value.judged_public_key(public_key) is None:
        raise SystemExit("upgrade-public-key 必须是单行 base64，不得含空白或引号")
    if installer_value.judged_https_url(manifest_url) is None:
        raise SystemExit("upgrade-manifest-url 必须是 https 地址，不得含空白或引号")


def validate_upgrade_backup_root(backup_root: str) -> None:
    """构建备份根校验（第五十一批 C，与 ISS -UpgradeBackupRoot 同口径）。

    空值表示不盖章（安装时按数据盘推导）；非空须是绝对盘符路径
    且不是盘根，不得含引号/反引号/$/换行——盖章值落在 PS1 双引号
    字面量里，这些字符会截断或展开成另一条路径。
    """
    if not backup_root:
        return
    if installer_value.judged_backup_root(backup_root) is None:
        raise SystemExit(
            "upgrade-backup-root 必须是绝对路径且不能是盘根"
            "（例如 D:\\JarvisBackups），不得含引号或 $"
        )


def inject_ps1(
    text: str, *, rebuild_head: str, packaging_head: str, built_at: str,
    upgrade_public_key: str = "", upgrade_manifest_url: str = "",
    upgrade_backup_root: str = "",
) -> str:
    """盖章 PS1 的构建溯源、升级信任锚与备份根占位，并复核无残留。"""
    validate_upgrade_trust(upgrade_public_key, upgrade_manifest_url)
    validate_upgrade_backup_root(upgrade_backup_root)
    if installer_value.judged_head(rebuild_head) is None \
            or installer_value.judged_head(packaging_head) is None \
            or installer_value.judged_built_at(built_at) is None:
        raise SystemExit("PS1 注入失败：构建溯源盖章形态不合法")
    values = {
        "__REBUILD_HEAD__": rebuild_head,
        "__PACKAGING_HEAD__": packaging_head,
        "__BUILT_AT__": built_at,
        "__UPGRADE_PUBLIC_KEY__": upgrade_public_key,
        "__UPGRADE_MANIFEST_URL__": upgrade_manifest_url,
        "__UPGRADE_BACKUP_ROOT__": upgrade_backup_root,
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
    parser.add_argument("--upgrade-public-key", default="", help="升级清单 Ed25519 公钥 base64（与 --upgrade-manifest-url 成对）")
    parser.add_argument("--upgrade-manifest-url", default="", help="升级清单 https 地址（与 --upgrade-public-key 成对）")
    parser.add_argument("--upgrade-backup-root", default="", help="构建备份根绝对路径（同 ISS -UpgradeBackupRoot；不给则安装时按数据盘推导）")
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
    for src_file, out_name in ((repo_root / "installer" / "jarvis-setup.nsi",
                                "jarvis-setup.nsi"),
                               (repo_root / "Install-Jarvis.ps1",
                                "Install-Jarvis.ps1")):
        if installer_value.same_path(out_dir / out_name, src_file) \
                or (out_dir / out_name).is_symlink():
            raise SystemExit("注入输出不得覆盖仓库源文件或跟随符号链接")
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
            upgrade_public_key=args.upgrade_public_key,
            upgrade_manifest_url=args.upgrade_manifest_url,
            upgrade_backup_root=args.upgrade_backup_root,
        ),
        encoding="utf-8-sig",
    )
    print(f"安装器 staging 已注入：版本 {version} / rebuild {rebuild_head} / packaging {packaging_head} / {built_at}")
    print(f"  NSI -> {nsi_out}")
    print(f"  PS1 -> {ps1_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
