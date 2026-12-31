#!/usr/bin/env python
"""构建一致性闸 + 构建信息注入 + 全文件 SHA256 构建清单。

防「旧产物混入新包」：Hughes 2026-12-18 装到的 2.0.0 与定版差距明显，
而包内没有任何可核对的构建身份（安装树无 .git，关于页 commit 恒空）。
本模块把构建身份变成构建前置条件与随包证据：

* ``preflight``（构建前，失败即停）：HEAD 可解析且与 ``--expect-head``
  一致；工作区干净——已跟踪文件改动、以及会被整树复制进 payload 的
  目录（src/ui2-workbench/console/scripts/config/packaging）里的未跟踪
  文件都算脏（它们会静默混进包）；``src/version.py`` 与
  ``pyproject.toml`` 版本一致；ui2 资产完整（入口/适配器/rig/sw/
  manifest 引用的图标/吉祥物 rig 资产）；单文件工作台现算 md5，
  盘上已有 single-file.html 与现算不一致即判定旧产物、停。
* ``stamp``：把 version/commit/branch/dirty/build_time + ui2 关键文件
  SHA256 + 单文件 md5/sha256 写进 payload 程序根 ``build-info.json``
  随包安装，运行时 ``src.build_info`` 只读它（关于页/健康端点/启动日志）。
* ``manifest``：payload 全文件清单（相对路径+字节数+SHA256+总摘要），
  写 ``build-manifest.json``；``verify`` 按清单复算，缺失/改动/多出
  任一即失败（__pycache__/*.pyc 除外，运行期生成物）。

跨平台纯标准库：Windows 构建脚本与 Linux 探测构建共用同一闸。
``SOURCE_DATE_EPOCH`` 可钉 build_time（可复现构建）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from src.common import packaging_value  # noqa: E402
BUILD_INFO_NAME = "build-info.json"
BUILD_MANIFEST_NAME = "build-manifest.json"

#: 会被 stage_payload 整树复制进 payload 的目录：其中未跟踪文件即旧产物风险。
PAYLOAD_SOURCE_DIRS: Tuple[str, ...] = (
    "src",
    "ui2-workbench",
    "console",
    "scripts",
    "config",
    "packaging",
)

UI2_REQUIRED: Tuple[str, ...] = (
    "ui2-workbench/index.html",
    "ui2-workbench/rig/rig-engine.js",
    "ui2-workbench/sw.js",
    "ui2-workbench/manifest.webmanifest",
    "ui2-workbench/icons/icon-192.png",
    "ui2-workbench/icons/icon-512.png",
)


class BuildInfoError(RuntimeError):
    """构建一致性闸失败：调用方必须停，不许带病出包。"""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise BuildInfoError(
            f"git {' '.join(args)} 失败（{repo}）：{proc.stderr.strip()}"
        )
    return proc.stdout.strip()


def repo_version(repo: Path) -> str:
    source = repo / "src" / "version.py"
    if source.is_symlink() or not source.is_file() \
            or source.stat().st_size > 1_000_000:
        raise BuildInfoError("src/version.py 不可读或过大（版本真源缺失）")
    matches = re.findall(
        r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']',
        source.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if len(matches) != 1 or packaging_value.exact_text(matches[0], 128) is None \
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.!+_-]*", matches[0]):
        raise BuildInfoError("src/version.py APP_VERSION 缺失/重复/形状不合法")
    return matches[0]


def _pyproject_version(repo: Path) -> Optional[str]:
    path = repo / "pyproject.toml"
    if not path.is_file():
        return None
    match = re.search(
        r'^version\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8"), re.MULTILINE
    )
    return match.group(1) if match else None


def git_state(repo: Path) -> Dict[str, Any]:
    if not (repo / ".git").exists():
        raise BuildInfoError(f"{repo} 不是 git 工作区（无 .git），无法确认构建 HEAD")
    commit = _git(repo, "rev-parse", "HEAD")
    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    porcelain = _git(repo, "status", "--porcelain")
    tracked_dirty: List[str] = []
    untracked_payload: List[str] = []
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        code, rel = line[:2], line[3:].strip().strip('"')
        if code == "??":
            top = rel.split("/", 1)[0]
            if top in PAYLOAD_SOURCE_DIRS and "__pycache__" not in rel.split("/"):
                untracked_payload.append(rel)
        else:
            tracked_dirty.append(rel)
    return {
        "commit": commit,
        "branch": branch,
        "tracked_dirty": tracked_dirty,
        "untracked_payload": untracked_payload,
        "dirty": bool(tracked_dirty or untracked_payload),
    }


def ui2_asset_report(repo: Path) -> Dict[str, Any]:
    missing = [
        rel
        for rel in UI2_REQUIRED
        if not (repo / rel).is_file() or (repo / rel).stat().st_size == 0
    ]
    # manifest.webmanifest 引用的图标必须真在盘上（引用了不存在的图标
    # 装完就是破图，构建期就该停）。
    manifest_path = repo / "ui2-workbench" / "manifest.webmanifest"
    if manifest_path.is_file():
        ok, manifest = packaging_value.read_strict_json_file(
            manifest_path, 1_000_000)
        icons = manifest.get("icons", []) if ok and type(manifest) is dict else None
        if type(icons) is not list or len(icons) > 1000:
            missing.append("ui2-workbench/manifest.webmanifest（JSON/图标形状损坏）")
            icons = []
        for icon in icons:
            raw = icon.get("src") if type(icon) is dict else None
            src = raw.lstrip("/") if type(raw) is str else ""
            if src.startswith("ui2/"):
                src = src[len("ui2/"):]
            if packaging_value.judged_relpath(src) is None:
                missing.append("ui2-workbench/manifest 图标引用形状不合法")
            elif not (repo / "ui2-workbench" / src).is_file() \
                    or (repo / "ui2-workbench" / src).is_symlink():
                missing.append(f"ui2-workbench/{src}（manifest 图标引用）")
    rig_assets = sorted(
        (repo / "ui2-workbench" / "rig" / "assets").glob("rig-*/rig.json")
    )
    if not rig_assets:
        missing.append("ui2-workbench/rig/assets/rig-*/rig.json（吉祥物 rig 资产）")
    hashes = {
        rel: _sha256_file(repo / rel)
        for rel in UI2_REQUIRED
        if (repo / rel).is_file()
    }
    return {"missing": missing, "sha256": hashes, "rig_count": len(rig_assets)}


def _load_single_file_builder(repo: Path):
    path = repo / "ui2-workbench" / "build-single-file.py"
    spec = importlib.util.spec_from_file_location("jarvis_build_single_file", path)
    if spec is None or spec.loader is None:
        raise BuildInfoError(f"无法加载单文件构建脚本：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def single_file_bytes(
    repo: Path, version: str, commit: str, branch: str = ""
) -> bytes:
    """现算单文件工作台字节（注入 version+commit，确定性：不含墙钟时间，
    同一 HEAD 每次现算 md5 一致，旧产物一比便知）。"""
    module = _load_single_file_builder(repo)
    return module.build(version=version, commit=commit, branch=branch).encode(
        "utf-8"
    )


def migration_revision(repo: Path) -> Optional[str]:
    """alembic head：未被任何 down_revision 引用的 revision（取文件名 stem）。"""
    versions = repo / "alembic" / "versions"
    if not versions.is_dir():
        return None
    revisions: Dict[str, str] = {}
    referenced = set()
    for path in sorted(versions.glob("*.py")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        rev = re.search(r"^revision[^=]*=\s*[\'\"]([^\'\"]+)[\'\"]", text, re.M)
        down = re.search(
            r"^down_revision[^=]*=\s*[\'\"]([^\'\"]+)[\'\"]", text, re.M
        )
        if rev:
            revisions[rev.group(1)] = path.stem
        if down:
            referenced.add(down.group(1))
    heads = [stem for rev, stem in revisions.items() if rev not in referenced]
    return sorted(heads)[-1] if heads else None


def preflight(
    repo: Path,
    *,
    expect_head: str = "",
    expect_branch: str = "integration/jarvis-2.0",
    allow_dirty: bool = False,
    single_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """构建前一致性闸。任一失败抛 BuildInfoError（汇总全部问题再停）。"""
    if type(allow_dirty) is not bool:
        raise BuildInfoError("allow_dirty 必须是真 bool")
    if expect_head and not re.fullmatch(r"[0-9a-f]{7,40}", expect_head):
        raise BuildInfoError("expect_head 必须是 7-40 位小写 hex")
    problems: List[str] = []
    version = repo_version(repo)
    pyproject_version = _pyproject_version(repo)
    if pyproject_version and pyproject_version != version:
        problems.append(
            f"版本不一致：src/version.py={version}，pyproject.toml={pyproject_version}"
        )
    state = git_state(repo)
    if expect_branch and state["branch"] != expect_branch:
        problems.append(
            f"分支不一致：期望 {expect_branch}，实际 {state['branch']}"
            f"（HEAD {state['commit'][:12]}）；目录名不作数，"
            "过期 worktree 构建即旧代码冒充新版，拒绝构建"
        )
    if expect_head and not state["commit"].startswith(expect_head):
        problems.append(
            f"HEAD 不一致：期望 {expect_head}，实际 {state['commit']}"
        )
    if state["dirty"] and not allow_dirty:
        if state["tracked_dirty"]:
            problems.append(
                "工作区有已跟踪改动（构建内容与 HEAD 不一致）："
                + "、".join(state["tracked_dirty"][:10])
            )
        if state["untracked_payload"]:
            problems.append(
                "payload 源目录有未跟踪文件（会静默混进包）："
                + "、".join(state["untracked_payload"][:10])
            )
    ui2 = ui2_asset_report(repo)
    if ui2["missing"]:
        problems.append("ui2 资产不完整：" + "、".join(ui2["missing"]))
    if ui2["missing"]:
        # 资产已缺，单文件现算必然失败；先报资产问题，不叠加堆栈。
        raise BuildInfoError(
            "构建一致性闸未通过，停止构建：\n- " + "\n- ".join(problems)
        )
    fresh = single_file_bytes(repo, version, state["commit"], state["branch"])
    fresh_md5 = hashlib.md5(fresh, usedforsecurity=False).hexdigest()
    existing = single_file or (repo / "ui2-workbench" / "single-file.html")
    existing_md5 = (
        hashlib.md5(existing.read_bytes(), usedforsecurity=False).hexdigest()
        if existing.is_file()
        else None
    )
    if existing_md5 is not None and existing_md5 != fresh_md5:
        problems.append(
            f"单文件工作台是旧产物：{existing} md5={existing_md5}，"
            f"按当前 HEAD 现算 md5={fresh_md5}；删除或重新生成后再构建"
        )
    if problems:
        raise BuildInfoError("构建一致性闸未通过，停止构建：\n- " + "\n- ".join(problems))
    return {
        "version": version,
        "commit": state["commit"],
        "branch": state["branch"],
        "dirty": state["dirty"],
        "ui2_sha256": ui2["sha256"],
        "ui2_rig_count": ui2["rig_count"],
        "single_file_md5": fresh_md5,
        "single_file_sha256": _sha256_bytes(fresh),
        "single_file_existing_md5": existing_md5,
    }


def build_time_now() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if epoch.isdigit():
        moment = datetime.fromtimestamp(int(epoch), tz=timezone.utc)
    else:
        moment = datetime.now(timezone.utc)
    return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stamp(
    repo: Path,
    app_dir: Path,
    *,
    expect_head: str = "",
    expect_branch: str = "integration/jarvis-2.0",
    allow_dirty: bool = False,
    build_time: str = "",
) -> Dict[str, Any]:
    """过闸后把构建信息写进 payload 程序根 build-info.json（随包安装）。

    含关于页六字段的构建侧真值：产品/前端（哈希标识）/后端版本、
    迁移版本、Runtime、Commit 与构建时间——运行时只读展示，不猜。
    """
    report = preflight(
        repo,
        expect_head=expect_head,
        expect_branch=expect_branch,
        allow_dirty=allow_dirty,
    )
    moment = build_time or build_time_now()
    index_path = repo / "ui2-workbench" / "index.html"
    info = {
        "schema": 1,
        "version": report["version"],
        "backend_version": report["version"],
        "commit": report["commit"],
        "branch": report["branch"],
        "dirty": report["dirty"],
        "build_time": moment,
        "build_time_utc": moment,
        "frontend": {
            "entry": "ui2-workbench/index.html",
            "bytes": index_path.stat().st_size if index_path.is_file() else None,
            "sha256": report["ui2_sha256"].get("ui2-workbench/index.html"),
            "single_file_md5": report["single_file_md5"],
            "single_file_sha256": report["single_file_sha256"],
        },
        "migration_revision": migration_revision(repo),
        "runtime": {
            "python": sys.version.split()[0],
            "requires_python": ">=3.12,<3.13",
            "desktop": "runtime/pythonw.exe",
        },
        "ui2_sha256": report["ui2_sha256"],
        "single_file_md5": report["single_file_md5"],
        "single_file_sha256": report["single_file_sha256"],
    }
    if build_time and packaging_value.exact_text(build_time) is None:
        raise BuildInfoError("build_time 形状不合法")
    app_dir.mkdir(parents=True, exist_ok=True)
    packaging_value.atomic_replace_text(
        app_dir / BUILD_INFO_NAME,
        json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    return info


def _manifest_entries(app_dir: Path, exclude: Path) -> List[Dict[str, Any]]:
    if app_dir.is_symlink() or not app_dir.is_dir():
        raise BuildInfoError("payload 目录不存在或为符号链接")
    exclude_abs = os.path.abspath(exclude)
    entries: List[Dict[str, Any]] = []
    for root, dirs, files in os.walk(app_dir, followlinks=False):
        dirs.sort()
        for name in sorted(dirs):
            if Path(root, name).is_symlink():
                raise BuildInfoError("payload 内含符号链接目录，拒绝打包")
        for name in sorted(files):
            path = Path(root, name)
            if os.path.abspath(path) == exclude_abs:
                continue
            if path.is_symlink() or not path.is_file():
                raise BuildInfoError("payload 内含符号链接/特殊文件，拒绝打包")
            rel = path.relative_to(app_dir).as_posix()
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if packaging_value.judged_relpath(rel) is None:
                raise BuildInfoError("payload 内含不合法相对路径，拒绝打包")
            entries.append(
                {"path": rel, "bytes": path.stat().st_size,
                 "sha256": _sha256_file(path)})
            if len(entries) > packaging_value.MAX_FILES:
                raise BuildInfoError("payload 文件数超限，拒绝打包")
    entries.sort(key=lambda entry: entry["path"])
    return entries


def _entries_digest(entries: List[Dict[str, Any]]) -> str:
    canonical = json.dumps(entries, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return _sha256_bytes(canonical)


def write_manifest(
    app_dir: Path, out_path: Path, info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """全文件 SHA256 构建清单。清单自身不计入（自引用无解），其余全计。"""
    judged_info = packaging_value.judged_build_info(info) if info else {}
    if judged_info is None:
        raise BuildInfoError("build info 形状不合法或含 secret 形字段，拒绝写清单")
    entries = _manifest_entries(app_dir, out_path)
    if not entries:
        raise BuildInfoError("payload 为空，拒绝写空清单")
    manifest = {
        "schema": 1,
        "build": judged_info,
        "file_count": len(entries),
        "total_bytes": sum(entry["bytes"] for entry in entries),
        "digest": _entries_digest(entries),
        "files": entries,
    }
    packaging_value.atomic_replace_text(
        out_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


def verify_manifest(app_dir: Path, manifest_path: Path) -> Dict[str, Any]:
    """按清单复算：缺失/改动/多出任一即失败（防装后文件被旧版覆盖）。"""
    ok, raw = packaging_value.read_strict_json_file(manifest_path)
    judged = packaging_value.judged_manifest_doc(raw, _entries_digest) if ok else None
    if judged is None:
        raise BuildInfoError("构建清单形状/对账不合法（schema/重复/计数/摘要）")
    expected = {entry["path"]: entry for entry in judged["entries"]}
    actual = {
        entry["path"]: entry
        for entry in _manifest_entries(app_dir, manifest_path)
    }
    problems: List[str] = []
    for rel, entry in expected.items():
        if rel not in actual:
            problems.append(f"缺失：{rel}")
        elif actual[rel]["sha256"] != entry["sha256"] \
                or actual[rel]["bytes"] != entry["bytes"]:
            problems.append(f"内容不一致（疑似旧文件覆盖）：{rel}")
    for rel in actual:
        if rel not in expected:
            problems.append(f"清单外多出文件：{rel}")
    if problems:
        raise BuildInfoError(
            "构建清单校验未通过：\n- " + "\n- ".join(problems[:20]))
    return {
        "file_count": len(expected),
        "digest": judged["digest"],
        "build": judged["build"],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="构建一致性闸 / 构建信息 / SHA256 清单")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--repo", default=str(REPO_ROOT))
        p.add_argument("--expect-head", default="")
        p.add_argument(
            "--expect-branch",
            default=os.environ.get(
                "JARVIS_BUILD_EXPECT_BRANCH", "integration/jarvis-2.0"
            ),
            help="构建分支硬校验（空字符串=不限，开发构建用）",
        )
        p.add_argument("--allow-dirty", action="store_true")

    p_pre = sub.add_parser("preflight", help="构建前校验 HEAD/干净度/ui2/单文件 md5")
    common(p_pre)
    p_pre.add_argument("--single-file", default="")

    p_stamp = sub.add_parser("stamp", help="写 build-info.json 进 payload 程序根")
    common(p_stamp)
    p_stamp.add_argument("--app-dir", required=True)
    p_stamp.add_argument("--build-time", default="")

    p_man = sub.add_parser("manifest", help="写全文件 SHA256 构建清单")
    p_man.add_argument("--app-dir", required=True)
    p_man.add_argument("--out", default="")

    p_ver = sub.add_parser("verify", help="按构建清单复算校验")
    p_ver.add_argument("--app-dir", required=True)
    p_ver.add_argument("--manifest", default="")

    p_rel = sub.add_parser("release-manifest", help="生成 releases 发布 manifest")
    p_rel.add_argument("--build-info", required=True, help="build-info.json 路径")
    p_rel.add_argument("--artifacts-dir", required=True)
    p_rel.add_argument("--artifact", action="append", required=True)
    p_rel.add_argument("--out", required=True)
    p_rel.add_argument("--acceptance-status", default="pending")
    p_rel.add_argument("--acceptance-by", default="")
    p_rel.add_argument("--acceptance-date", default="")

    p_vrel = sub.add_parser("verify-release", help="复核发布目录（入 latest 前后）")
    p_vrel.add_argument("--dir", required=True)
    p_vrel.add_argument("--allow-pending", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "preflight":
            result = preflight(
                Path(args.repo),
                expect_head=args.expect_head,
                expect_branch=args.expect_branch,
                allow_dirty=args.allow_dirty,
                single_file=Path(args.single_file) if args.single_file else None,
            )
        elif args.command == "stamp":
            result = stamp(
                Path(args.repo),
                Path(args.app_dir),
                expect_head=args.expect_head,
                expect_branch=args.expect_branch,
                allow_dirty=args.allow_dirty,
                build_time=args.build_time,
            )
        elif args.command == "manifest":
            app_dir = Path(args.app_dir)
            out = Path(args.out) if args.out else app_dir / BUILD_MANIFEST_NAME
            info = {}
            info_path = app_dir / BUILD_INFO_NAME
            if info_path.is_file():
                ok, info = packaging_value.read_strict_json_file(info_path)
                if not ok or type(info) is not dict:
                    raise BuildInfoError("build-info.json 形状不合法")
            result = write_manifest(app_dir, out, info)
            result = {
                "file_count": result["file_count"],
                "total_bytes": result["total_bytes"],
                "digest": result["digest"],
                "build": result["build"],
            }
        elif args.command == "release-manifest":
            ok, build = packaging_value.read_strict_json_file(Path(args.build_info))
            if not ok or type(build) is not dict:
                raise BuildInfoError("build-info.json 形状不合法")
            result = release_manifest(
                build,
                Path(args.artifacts_dir),
                artifact_names=args.artifact,
                acceptance_status=args.acceptance_status,
                acceptance_by=args.acceptance_by,
                acceptance_date=args.acceptance_date,
            )
            packaging_value.atomic_replace_text(
                Path(args.out),
                json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        elif args.command == "verify-release":
            result = verify_release_dir(
                Path(args.dir), require_accepted=not args.allow_pending
            )
        else:
            app_dir = Path(args.app_dir)
            manifest_path = (
                Path(args.manifest) if args.manifest else app_dir / BUILD_MANIFEST_NAME
            )
            result = verify_manifest(app_dir, manifest_path)
    except BuildInfoError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# ---------------------------------------------------------------------------
# releases/latest 唯一入口：发布 manifest 生成与入仓复核（设计 §二/§三）
# ---------------------------------------------------------------------------

RELEASE_MANIFEST_SCHEMA = "jarvis.release-manifest/1"


def release_manifest(
    build: Dict[str, Any],
    artifacts_dir: Path,
    *,
    artifact_names: List[str],
    acceptance_status: str = "pending",
    acceptance_by: str = "",
    acceptance_date: str = "",
    test_status: Optional[Dict[str, str]] = None,
    builder: Optional[Dict[str, str]] = None,
    previous: str = "",
) -> Dict[str, Any]:
    """按设计 schema 生成发布 manifest；artifacts 哈希现算，不手填。"""
    judged = packaging_value.judged_release_build(build)
    status = packaging_value.judged_acceptance_status(acceptance_status)
    if judged is None or status is None:
        raise BuildInfoError("build/acceptance 形状不合法，拒绝生成发布 manifest")
    for text in (acceptance_by, acceptance_date, previous):
        if text != "" and packaging_value.exact_text(text) is None:
            raise BuildInfoError("acceptance/rollback 形状不合法")
    judged_test = packaging_value.judged_text_map(
        test_status or {}, ("ci_run", "full_regression", "smoke",
                            "windows_install_e2e"))
    judged_builder = packaging_value.judged_text_map(
        builder or {"kind": "local", "workflow": "", "run_id": "", "host": ""},
        ("kind", "workflow", "run_id", "host"))
    if judged_test is None or judged_builder is None:
        raise BuildInfoError("test_status/builder 形状不合法")
    if type(artifact_names) is not list or not artifact_names \
            or len(artifact_names) > 1000:
        raise BuildInfoError("artifacts 必须是非空列表")
    artifacts, seen = [], set()
    for name in artifact_names:
        rel = packaging_value.judged_relpath(name)
        if rel is None or rel in seen:
            raise BuildInfoError("artifact 名不合法或重复")
        seen.add(rel)
        path = artifacts_dir / rel
        if path.is_symlink() or not path.is_file():
            raise BuildInfoError(f"发布产物缺失或为符号链接：{rel}")
        artifacts.append(
            {"file": rel, "bytes": path.stat().st_size,
             "sha256": _sha256_file(path), "signed": False})
    frontend = judged["frontend"]
    return {
        "schema": RELEASE_MANIFEST_SCHEMA,
        "product": "JARVIS",
        "version": judged["version"],
        "commit": judged["commit"],
        "branch": judged["branch"],
        "build_time_utc": judged["build_time_utc"] or judged["build_time"],
        "builder": judged_builder,
        "frontend": {
            "entry": frontend.get("entry") or "ui2-workbench/index.html",
            "bytes": frontend.get("bytes"),
            "sha256": frontend.get("sha256"),
            "single_file": "JARVIS-工作台-真后端版.html",
            "single_file_sha256": frontend.get("single_file_sha256"),
        },
        "backend": {
            "version": judged["backend_version"] or judged["version"],
            "version_source": "src/version.py APP_VERSION",
        },
        "migration_revision": judged["migration_revision"],
        "runtime": judged["runtime"],
        "artifacts": artifacts,
        "test_status": judged_test,
        "acceptance": {"status": status, "by": acceptance_by,
                       "date": acceptance_date},
        "opensource": {
            "repo": "yhd952700-prog/jarvis",
            "public_commit": "",
            "synced_from_commit": "",
        },
        "rollback": {"previous": previous},
    }


def verify_release_dir(release_dir: Path, *, require_accepted: bool = True) -> Dict[str, Any]:
    """入 latest 前后复核：manifest 必填字段、产物哈希、验收门。

    acceptance 非 accepted（或 by/date 空）且 require_accepted 时拒绝——
    未验收包只许 staging/quarantine 登记，不许进 latest。
    """
    if type(require_accepted) is not bool:
        raise BuildInfoError("require_accepted 必须是真 bool")
    manifest_path = release_dir / "manifest.json"
    if not manifest_path.is_file():
        raise BuildInfoError(f"发布目录缺 manifest.json：{release_dir}")
    ok, manifest = packaging_value.read_strict_json_file(manifest_path)
    if not ok or type(manifest) is not dict:
        raise BuildInfoError("发布 manifest 形状不合法（严格 JSON/重复键）")
    problems: List[str] = []
    if manifest.get("schema") != RELEASE_MANIFEST_SCHEMA:
        problems.append("schema 不符")
    for field in ("version", "commit", "branch", "build_time_utc",
                  "migration_revision"):
        if packaging_value.exact_text(manifest.get(field)) is None:
            problems.append(f"manifest 必填字段缺失/形状不合法：{field}")
    commit = manifest.get("commit")
    if type(commit) is str and commit and not re.fullmatch(r"[0-9a-f]{40}", commit):
        problems.append("commit 必须是完整 40 位")
    if manifest.get("branch") != "integration/jarvis-2.0":
        problems.append("branch 必须是 integration/jarvis-2.0")
    frontend = manifest.get("frontend")
    if type(frontend) is not dict or any(
            packaging_value.judged_sha256(frontend.get(field)) is None
            for field in ("sha256", "single_file_sha256")):
        problems.append("frontend 哈希缺失/形状不合法")
    raw_artifacts = manifest.get("artifacts")
    artifacts, seen = [], set()
    if type(raw_artifacts) is not list or not raw_artifacts \
            or len(raw_artifacts) > 1000:
        problems.append("artifacts 必须是非空列表")
    else:
        for raw in raw_artifacts:
            artifact = packaging_value.judged_artifact(raw)
            if artifact is None or artifact["file"] in seen:
                problems.append("artifact 形状不合法或重复")
                continue
            seen.add(artifact["file"])
            artifacts.append(artifact)
    for artifact in artifacts:
        path = release_dir / artifact["file"]
        if path.is_symlink() or not path.is_file():
            problems.append(f"产物缺失或为符号链接：{artifact['file']}")
        elif _sha256_file(path) != artifact["sha256"] or (
                "bytes" in artifact
                and path.stat().st_size != artifact["bytes"]):
            problems.append(f"产物 SHA256/字节数不一致：{artifact['file']}")
    acceptance = packaging_value.judged_text_map(
        manifest.get("acceptance") or {}, ("status", "by", "date"))
    if acceptance is None or packaging_value.judged_acceptance_status(
            acceptance["status"]) is None:
        problems.append("acceptance 形状不合法")
        acceptance = {"status": "", "by": "", "date": ""}
    if require_accepted and (
        acceptance["status"] != "accepted"
        or not acceptance["by"] or not acceptance["date"]
    ):
        problems.append("acceptance 未 accepted（或 by/date 空），禁止进入 latest")
    test_status = packaging_value.judged_text_map(
        manifest.get("test_status") or {},
        ("ci_run", "full_regression", "smoke", "windows_install_e2e"))
    if test_status is None:
        problems.append("test_status 形状不合法")
        test_status = {}
    if require_accepted and any(
        not test_status.get(key)
        for key in ("ci_run", "full_regression", "smoke", "windows_install_e2e")
    ):
        problems.append("test_status 四项未填全，禁止 acceptance=accepted 入 latest")
    if problems:
        raise BuildInfoError("发布目录复核未通过：\n- " + "\n- ".join(problems))
    return {
        "version": manifest.get("version"),
        "commit": commit,
        "artifacts": len(artifacts),
        "acceptance": acceptance["status"],
    }
