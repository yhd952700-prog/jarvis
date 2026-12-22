#!/usr/bin/env python3
"""打包工具链钉死表（Phase 3 repro 线，单一真源）。

为什么要有这个文件
------------------
打包链用到的外部工具（makensis、osslsigncode、uv、Python venv 等）装在
apt / ~/.local/bin / 系统路径里，版本漂移会让同一个干净树打出不同的包；
apt 装的 makensis / osslsigncode 主机重启即丢，丢了之后旧脚本要么静默用错
版、要么在半路才炸。0.8.0 打包的六连败就是配额 + tmpfile 临时目录问题，
不是工具本身坏——工具链的状态必须在开跑前就显性化。

用法::

    python packaging/toolchain.py                  # 自检本机 Linux 链
    python packaging/toolchain.py --platform windows
    python packaging/toolchain.py --frontend-from-source  # 另检 node/npm
    python packaging/toolchain.py --json

入口脚本（``stage_payload.py`` / ``make_release.py`` / ``build_release.py`` /
``build_windows_installer.ps1``）在开头调 :func:`require`，不满足即显性失败
并打印获取方式，绝不静默用错版。

版本口径
--------
* ``==``：精确钉死（uv / makensis / osslsigncode / openssl / node / npm）。
  升级必须改这里的钉死值 + 重跑可重现验证，不许在调用处放宽。
* ``>=3.12,<3.13``：Python 解释器只钉 minor（pyproject 的 requires-python
  与 .python-version 同口径）；patch 版本只记录，不卡。
* Debian 修订后缀（如 makensis 的 ``-4ubuntu1``、osslsigncode 的 ``-2``）
  是打包修订，不卡；卡的是上游版本（3.09 / 2.8），完整包版本写进报告备查。
* ``zlib``（Python 内建）：ZIP 字节依赖它，只记录版本、不卡——换 zlib
  大版本须重跑可重现验证。

平台分流
--------
* Linux 链：python / uv / makensis / osslsigncode / openssl / git。
  stage_payload（Windows CPython + win32 运行时）与 ISCC / Authenticode
  是 Windows-only，Linux 自检里记为 ``windows-only``，不算失败。
* Windows 链：python / uv / powershell / ISCC 6 / git。
  makensis / osslsigncode 是 Linux 交叉路的工具，Windows 自检里不算失败。
* node 是双引擎 sidecar 的随包运行时（钉版 24.24.0，Rakazo ^24.24），
  也是 ``-BuildFrontendFromSource`` 的构建工具；npm 只在重建前端时需要，
  默认口径用仓库根 console/ 正典 dist，不建前端。
"""
from __future__ import annotations

import argparse
import json
import platform as _platform
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent

#: 本轮实测通过的钉死版本（2026-12-08，本机）。
#: 改这里 = 改发布基线，须同步重跑 packaging/build_release.py --verify-repro。
PINNED = {
    "python_min": (3, 12),
    "python_max_exclusive": (3, 13),
    "python_patch_observed": "3.12.3",
    "uv": "0.13.13",
    "makensis_nsis": "3.09",
    "makensis_deb_observed": "3.09-4ubuntu1",
    "osslsigncode": "2.8",
    "osslsigncode_deb_observed": "2.8-2",
    "openssl": "3.0.13",
    "git_min": "2.40",
    "node": "24.24.0",
    "npm": "10.9.4",
    "zlib_observed": "1.3",
    "iscc": "6",
}

#: makensis 临时文件规则（0.8.0 六连败教训，memory/2026-12-04）：
#: makensis 用 tmpfile() 在 /tmp 中转数据（950M 载荷），/tmp 是 512M tmpfs，
#: 写满即 SIGBUS；配额满时 /home 上的 O_TMPFILE mmap 扩展也会失败。
#: TMPDIR 不被 makensis 认；解法是清配额 + temp 改走纯 tmpfs
#: （``unshare -rm`` 内 bind 有余量的目录到 /tmp）。
#: 本文件只记录规则，执行由 build_release.py 的 NSIS 步骤负责。
MAKENSIS_TMP_RULE = (
    "makensis 用 tmpfile() 在 /tmp 中转数据，TMPDIR 不被认；"
    "/tmp 为 512M tmpfs，载荷超过余量即 SIGBUS。编大安装器前必须："
    "① 清磁盘配额（删已关闭段的 qc-tmp 等）；"
    "② temp 改走纯 tmpfs（unshare -rm 内 bind 有余量目录到 /tmp）。"
)

#: osslsigncode 时间戳依赖外网 TSA（http://timestamp.digicert.com）；
#: 签名时间进 PE，签名后的 exe 字节本就不可重现——可重现比对只做到
#: 签名前（见 build_release.py 的 NSIS 步骤），签名时间属已声明差异。
SIGNING_NOTE = (
    "osslsigncode 签名依赖外网 TSA（http://timestamp.digicert.com），"
    "签名时间写进 PE；签名后 exe 不可字节重现，可重现验证以签名前产物为准。"
)


@dataclass(frozen=True)
class ToolSpec:
    """一个外部工具的钉死条目。"""

    name: str
    required: str
    platforms: Tuple[str, ...]
    acquire: str
    check: str  # 自检方法（供人读）；真正执行见 _CHECKS
    note: str = ""


TOOLCHAIN: Tuple[ToolSpec, ...] = (
    ToolSpec(
        name="python",
        required=">=3.12,<3.13（patch 实测 3.12.3）",
        platforms=("linux", "windows"),
        acquire="仓库 .python-version（3.12）；构建解释器用 venv-v6 或 "
                "`uv sync --frozen` 新建的 venv",
        check="sys.version_info",
        note="pyproject requires-python 与 .python-version 同口径；"
             "stage_payload 复制构建机 CPython 作离线运行时，解释器 minor 一变包就变。",
    ),
    ToolSpec(
        name="uv",
        required="==0.13.13",
        platforms=("linux", "windows"),
        acquire="Linux: curl -LsSf https://astral.sh/uv/install.sh | sh "
                "（装到 ~/.local/bin/uv）；Windows: pip install uv==0.13.13 "
                "或官方安装器。锁文件 uv.lock 由 uv 解，版本一变锁行为可变。",
        check="`uv --version`",
        note="requirements.txt 由 `uv pip compile --universal --extra google "
             "--extra codegraph --extra context-compression "
             "--constraint requirements.txt "
             "--constraint packaging/google-extra-constraints.txt "
             "--constraint packaging/codegraph-context-extra-constraints.txt "
             "pyproject.toml` 生成（google/codegraph/context-compression "
             "extra 正式纳入发行锁、版本与 uv.lock 对齐；headroom-ai 本体 "
             "--no-deps 钉版由 prepare_release_venv.ps1 装入），"
             "275 个 == 钉死；发布 venv 须按锁建（见 prepare_release_venv.ps1）",
    ),
    ToolSpec(
        name="makensis",
        required="NSIS ==3.09（Debian 包实测 3.09-4ubuntu1）",
        platforms=("linux",),
        acquire="`sudo apt-get install -y nsis`（apt 装，主机重启即丢，"
                "每次打包前须重装或自检发现后重装）",
        check="`makensis -VERSION` → v3.09-4",
        note=MAKENSIS_TMP_RULE,
    ),
    ToolSpec(
        name="osslsigncode",
        required="==2.8（Debian 包实测 2.8-2，OpenSSL 3.0.13）",
        platforms=("linux",),
        acquire="`sudo apt-get install -y osslsigncode`（apt 装，主机重启即丢）",
        check="`osslsigncode --version`",
        note=SIGNING_NOTE,
    ),
    ToolSpec(
        name="openssl",
        required="==3.0.13",
        platforms=("linux",),
        acquire="系统包 `openssl`（随 osslsigncode 的 libssl 一起钉）",
        check="`openssl version`",
        note="installer/sign-setup.sh 用它验证书；osslsigncode 链接同一版本。",
    ),
    ToolSpec(
        name="git",
        required=">=2.40",
        platforms=("linux", "windows"),
        acquire="系统包 git",
        check="`git --version`",
        note="一键构建用它核干净树 + 取 HEAD 提交时间作默认 released_at。",
    ),
    ToolSpec(
        name="node",
        required="==24.24.0（双引擎随包运行时钉版；-BuildFrontendFromSource 时亦用此版）",
        platforms=("linux", "windows"),
        acquire="Node.js 官方安装包 / nvm（.nvmrc 已钉 24.24.0）",
        check="`node --version`",
        note="双引擎 sidecar 随包 Node 钉版（Rakazo ^24.24），与 "
             "packaging/dual-engine-manifest.json / sidecar/package.json "
             "engines / .nvmrc 同一钉版面；本机系统 Node 实测 v24.22.1、钉版 24.24.0 已另行实装于开发机 tools 目录供测试真跑，"
             "差距登记于 manifest node.local_gap，payload 构建以 official_sha256 哈希门校验暂存"
             "node.exe 为官方本体。前端默认仍用 console/ 正典 dist 不重建。",
    ),
    ToolSpec(
        name="npm",
        required="==10.9.4（仅 -BuildFrontendFromSource 时需要）",
        platforms=("linux", "windows"),
        acquire="随 node 安装",
        check="`npm --version`",
        note="只在显式从 apps 源码重建前端时需要；10.9.4 为随 Node "
             "24.22.1 的实测值；钉版 24.24.0 随附 npm 实测 11.21.3（2026-12-19），前端构建钉值更新须经构建验证后另行。",
    ),
    ToolSpec(
        name="powershell",
        required="Windows PowerShell 5.1 或 PowerShell 7",
        platforms=("windows",),
        acquire="Windows 自带（5.1）或 https://aka.ms/powershell",
        check="Windows 上 `$PSVersionTable.PSVersion`",
        note="build_windows_installer.ps1 / sign_installer.ps1 的宿主。",
    ),
    ToolSpec(
        name="iscc",
        required="Inno Setup ==6（ISCC.exe）",
        platforms=("windows",),
        acquire="https://jrsoftware.org/isdl.php（Inno Setup 6）",
        check="build_windows_installer.ps1 按 ProgramFiles 路径探测 ISCC.exe",
        note="缺失时 build_windows_installer.ps1 明确退出码 2、不伪造 exe。",
    ),
)

#: 本链明确不用的工具——写出来防漂移：谁再引它们进来，须先改这里。
NOT_USED = (
    ("zip", "Info-ZIP zip：链内不调用；ZIP 唯一写入方是 Python zipfile"
            "（make_release.py，FIXED_ZIP_TIME + compresslevel=9）。"),
    ("7z", "不调用；不要引进来代替 zipfile。"),
    ("signtool", "Windows SDK signtool：链内不调用；Windows 签名用 PowerShell "
                "Set-AuthenticodeSignature（sign_installer.ps1），Linux 交叉签名用 osslsigncode。"),
)

_VERSION_RE = re.compile(r"(\d+(?:\.\d+){1,3})")


def _run(cmd: List[str]) -> Optional[str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (proc.stdout or "") + (proc.stderr or "")
    return out.strip() or None


def _first_version(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    match = _VERSION_RE.search(text)
    return match.group(1) if match else None


def _which(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    # uv 默认装到 ~/.local/bin，未必在 PATH 里。
    if name == "uv":
        candidate = Path.home() / ".local" / "bin" / "uv"
        if candidate.is_file():
            return str(candidate)
    return None


def _version_tuple(text: str) -> Tuple[int, ...]:
    return tuple(int(part) for part in text.split(".") if part.isdigit())


def check_python() -> Tuple[str, str]:
    import zlib

    found = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    status = (
        "ok"
        if PINNED["python_min"] <= sys.version_info[:2] < PINNED["python_max_exclusive"]
        else "mismatch"
    )
    detail = f"zlib {zlib.ZLIB_VERSION}（实测钉死值 {PINNED['zlib_observed']}）"
    if zlib.ZLIB_VERSION != PINNED["zlib_observed"]:
        detail += " —— zlib 版本与实测值不同，ZIP 字节可能漂移，须重跑可重现验证"
    return status, f"{found}；{detail}"


def check_uv() -> Tuple[str, str]:
    path = _which("uv")
    if not path:
        return "missing", "PATH 与 ~/.local/bin/uv 均无 uv"
    found = _first_version(_run([path, "--version"]))
    if not found:
        return "mismatch", f"{path} 存在但 --version 读不到版本号"
    return ("ok" if found == PINNED["uv"] else "mismatch"), found


def check_makensis() -> Tuple[str, str]:
    path = _which("makensis")
    if not path:
        return "missing", "PATH 无 makensis"
    raw = _run([path, "-VERSION"])
    found = _first_version(raw)
    if not found:
        return "mismatch", f"{path} 存在但 -VERSION 读不到版本号（原始输出 {raw!r}）"
    # Debian 修订后缀（-4ubuntu1）不卡，只卡上游版本 3.09。
    base = found.split("-")[0]
    return (
        ("ok" if base == PINNED["makensis_nsis"] else "mismatch"),
        f"NSIS {found}（原始输出 {raw!r}；Debian 包实测 {PINNED['makensis_deb_observed']}）",
    )


def check_osslsigncode() -> Tuple[str, str]:
    path = _which("osslsigncode")
    if not path:
        return "missing", "PATH 无 osslsigncode"
    found = _first_version(_run([path, "--version"]))
    if not found:
        return "mismatch", f"{path} 存在但 --version 读不到版本号"
    return ("ok" if found == PINNED["osslsigncode"] else "mismatch"), found


def check_openssl() -> Tuple[str, str]:
    path = _which("openssl")
    if not path:
        return "missing", "PATH 无 openssl"
    found = _first_version(_run([path, "version"]))
    if not found:
        return "mismatch", f"{path} 存在但 version 读不到版本号"
    return ("ok" if found == PINNED["openssl"] else "mismatch"), found


def check_git() -> Tuple[str, str]:
    path = _which("git")
    if not path:
        return "missing", "PATH 无 git"
    found = _first_version(_run([path, "--version"]))
    if not found:
        return "mismatch", f"{path} 存在但 --version 读不到版本号"
    ok = _version_tuple(found) >= _version_tuple(PINNED["git_min"])
    return ("ok" if ok else "mismatch"), found


def check_node() -> Tuple[str, str]:
    path = _which("node")
    if not path:
        return "missing", "PATH 无 node"
    found = _first_version(_run([path, "--version"]))
    if not found:
        return "mismatch", f"{path} 存在但 --version 读不到版本号"
    return ("ok" if found == PINNED["node"] else "mismatch"), found


def check_npm() -> Tuple[str, str]:
    path = _which("npm")
    if not path:
        return "missing", "PATH 无 npm"
    found = _first_version(_run([path, "--version"]))
    if not found:
        return "mismatch", f"{path} 存在但 --version 读不到版本号"
    return ("ok" if found == PINNED["npm"] else "mismatch"), found


def check_powershell() -> Tuple[str, str]:
    if sys.platform != "win32":
        return "windows-only", "Windows-only 工具，Linux 自检不考核"
    path = _which("powershell") or _which("pwsh")
    if not path:
        return "missing", "Windows 上找不到 powershell/pwsh"
    return "ok", path


def check_iscc() -> Tuple[str, str]:
    if sys.platform != "win32":
        return "windows-only", "Windows-only 工具，Linux 自检不考核"
    path = _which("iscc")
    if path:
        return "ok", path
    return "missing", "PATH 无 ISCC.exe（build_windows_installer.ps1 会按 ProgramFiles 路径再探）"


_CHECKS: Dict[str, Callable[[], Tuple[str, str]]] = {
    "python": check_python,
    "uv": check_uv,
    "makensis": check_makensis,
    "osslsigncode": check_osslsigncode,
    "openssl": check_openssl,
    "git": check_git,
    "node": check_node,
    "npm": check_npm,
    "powershell": check_powershell,
    "iscc": check_iscc,
}


@dataclass
class CheckItem:
    name: str
    required: str
    status: str  # ok | missing | mismatch | windows-only | not-applicable
    found: str
    acquire: str
    note: str = ""


@dataclass
class CheckReport:
    platform: str
    items: List[CheckItem] = field(default_factory=list)

    @property
    def failures(self) -> List[CheckItem]:
        return [item for item in self.items if item.status in ("missing", "mismatch")]

    @property
    def ok(self) -> bool:
        return not self.failures


def check_all(platform: str, *, frontend_from_source: bool = False) -> CheckReport:
    """自检指定平台的工具链。node/npm 只在 frontend_from_source 时考核。"""
    report = CheckReport(platform=platform)
    for spec in TOOLCHAIN:
        if platform not in spec.platforms:
            report.items.append(CheckItem(
                name=spec.name, required=spec.required,
                status="not-applicable", found=f"非 {platform} 链工具",
                acquire=spec.acquire, note=spec.note,
            ))
            continue
        if spec.name in ("node", "npm") and not frontend_from_source:
            report.items.append(CheckItem(
                name=spec.name, required=spec.required,
                status="not-applicable",
                found="默认口径不用（正典 dist 原样入包，不重建前端）",
                acquire=spec.acquire, note=spec.note,
            ))
            continue
        status, found = _CHECKS[spec.name]()
        report.items.append(CheckItem(
            name=spec.name, required=spec.required, status=status,
            found=found, acquire=spec.acquire, note=spec.note,
        ))
    return report


def format_report(report: CheckReport, *, verbose: bool = False) -> str:
    lines = [f"[toolchain] 平台 {report.platform} 自检："]
    for item in report.items:
        mark = {"ok": "OK", "missing": "缺失", "mismatch": "版本不符",
                "windows-only": "Windows-only", "not-applicable": "不适用"}.get(
            item.status, item.status)
        lines.append(f"  [{mark}] {item.name}: 要求 {item.required}；实测 {item.found}")
        if item.status in ("missing", "mismatch"):
            lines.append(f"         获取：{item.acquire}")
        if verbose and item.note:
            lines.append(f"         注：{item.note}")
    if report.failures:
        lines.append(
            f"[toolchain] {len(report.failures)} 项不满足，拒绝继续。"
            "按上方「获取」补齐/重装后重试；不要降级绕过、不要静默用错版。"
        )
    else:
        lines.append("[toolchain] 全部通过。")
    return "\n".join(lines)


def require(platform: str, *, frontend_from_source: bool = False) -> CheckReport:
    """入口脚本开头调用：不满足即 SystemExit（显性失败）。"""
    report = check_all(platform, frontend_from_source=frontend_from_source)
    print(format_report(report), flush=True)
    if not report.ok:
        raise SystemExit(
            "工具链自检未通过（见上）。版本漂移会致包不可重现，拒绝继续。"
        )
    return report


def require_python() -> None:
    """只核解释器（make_release 等纯 Python 入口的最小自检）。

    make_release 的唯一外部工具依赖就是解释器本身（ZIP 字节依赖其 zlib）；
    全量工具链（makensis/osslsigncode 等）不归它管，由一键入口核。
    """
    status, found = check_python()
    print(
        f"[toolchain] python: 要求 >=3.12,<3.13；实测 {found}",
        flush=True,
    )
    if status != "ok":
        raise SystemExit(
            "工具链自检未通过：Python 解释器版本不满足打包要求（见上）。"
        )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="打包工具链自检（钉死版本表见 packaging/toolchain.py）")
    parser.add_argument("--platform", default="linux" if sys.platform != "win32" else "windows",
                        choices=("linux", "windows"))
    parser.add_argument("--frontend-from-source", action="store_true",
                        help="另考核 node/npm（从 apps 源码重建前端时才需要）")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    report = check_all(args.platform, frontend_from_source=args.frontend_from_source)
    if args.json:
        print(json.dumps({
            "platform": report.platform,
            "ok": report.ok,
            "items": [
                {"name": i.name, "required": i.required, "status": i.status,
                 "found": i.found, "acquire": i.acquire}
                for i in report.items
            ],
        }, ensure_ascii=False, indent=2))
    else:
        print(format_report(report, verbose=args.verbose))
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
