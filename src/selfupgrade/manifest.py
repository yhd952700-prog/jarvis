"""release-lock 完整性校验：MANIFEST / CURRENT / STAMP-LOG / 逐文件哈希。

失败输出必须能回答四个问题：哪个文件、期望哈希、实际哈希、改了几行哪几行。
「期望内容」优先从 ``MANIFEST.source_commit`` 用 ``git show`` 取回；取不到时
退化为只报哈希与行数差异，并标 ``diff_unavailable``。

形状判定归 ``src.common.drift_value``（drift-check 20261226）：
垃圾清单形状记问题不崩、容器不骑行，target/source 穿越出
盖章目录/仓库一律拒绝不读，``check_source`` 只认真 True。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_bytes, read_bounded_text

import difflib
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from src.common import drift_value as _dv
from src.common.hash_chain import canonical_json_text as canonical_json
from src._time import utc_now_iso_aware_seconds as utc_now

from .models import (
    EXIT_ARG_IO,
    EXIT_DIFF,
    EXIT_NOT_VERIFIED,
    EXIT_PASS,
    FileFailure,
    SelfUpgradeVerifyResult,
)

VERSION_LINE = re.compile(r'(?m)^(\s*#define\s+AppVersion\s+)"[^"]*"')
MAX_DIFF_LINES = 20
_MAX_ENTRIES = 10000
_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")


def sha256_bytes(data: bytes) -> str:
    if not isinstance(data, (bytes, bytearray)):
        return hashlib.sha256(b"").hexdigest()
    return hashlib.sha256(bytes(data)).hexdigest()


def sha256_file(path: Path) -> str:
    from ..common.file_hash import sha256_file as _go_sha256_file

    return _go_sha256_file(path)


def read_json(path: Path) -> dict[str, Any]:
    """只回 dict；坏 JSON/非 dict 读空 dict（调用方记问题）。"""
    text = _dv.judged_path_text(path)
    if text is None:
        return {}
    try:
        obj = load_json_file(Path(text), encoding="utf-8-sig")
    except (OSError, ValueError):
        return {}
    return obj if isinstance(obj, dict) else {}


def normalize_content(target: str, mode: str, data: bytes) -> bytes:
    """只对安装器定义做版本行规范化；其余保持原字节。"""
    if not isinstance(data, (bytes, bytearray)):
        return b""
    data = bytes(data)
    rel = _dv.judged_rel_path(target)
    if (_dv.judged_mode(mode) == "normalized" and rel is not None
            and rel.endswith("installer/jarvis.iss")):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return data
        text = VERSION_LINE.sub(r'\1"@VERSION@"', text)
        return text.encode("utf-8")
    return data


def relaxed_version_test(source: str) -> str:
    """把硬编码版本断言换成「格式 + 跨文件一致」，并补 frontend package 断言。

    这是 ``tests/test_version_consistency.py`` 盖章副本的派生规则：仓库原件不改，
    自升级在 staging 里用这份副本，升版后不会自己挡住自己。
    """
    if not isinstance(source, str):
        return ""
    try:
        source.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    out = re.sub(r'(?m)^\s*assert APP_VERSION == "[^"]+"\s*$', "", source)
    extra = '''

def test_frontend_package_version_matches():
    """前端子包版本也必须跟真源一致（版本真相源已迁 frontend/，
    console 退役步5；旧 console-src 版本不再是门）。"""
    assert json.loads(_read(REPO / "frontend" / "package.json"))["version"] == APP_VERSION
'''
    if "test_frontend_package_version_matches" not in out:
        out = out.rstrip() + "\n" + extra
    return out


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            check=False,
            timeout=120,
        )
    except (subprocess.TimeoutExpired, OSError):
        return subprocess.CompletedProcess(
            ["git", "-C", str(repo), *args], 124, stdout=b"", stderr=b"git timed out")


def git_show(repo: Path, commit: str, target: str) -> bytes | None:
    repo_text = _dv.judged_path_text(repo)
    rel = _dv.judged_rel_path(target)
    if (repo_text is None or rel is None
            or not isinstance(commit, str)
            or not _COMMIT_RE.match(commit.strip())):
        return None
    proc = _git(Path(repo_text), "show", f"{commit.strip()}:{rel}")
    return proc.stdout if proc.returncode == 0 else None


def _diff_report(expected: bytes, actual: bytes) -> tuple[int, int, list[str]]:
    if not isinstance(expected, (bytes, bytearray)):
        expected = b""
    if not isinstance(actual, (bytes, bytearray)):
        actual = b""
    exp = bytes(expected).decode("utf-8", "replace").splitlines()
    act = bytes(actual).decode("utf-8", "replace").splitlines()
    diff = list(
        difflib.unified_diff(exp, act, fromfile="stamped", tofile="actual", lineterm="")
    )
    added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    body = [line for line in diff[2:] if not line.startswith("@@")]
    return added, removed, body[:MAX_DIFF_LINES]


def _fail(problems: list[str]) -> SelfUpgradeVerifyResult:
    return SelfUpgradeVerifyResult(
        ok=False, exit_code=EXIT_ARG_IO, problems=problems,
        checked_at=utc_now())


def verify_manifest(
    repo: Path,
    lock_dir: Path,
    *,
    check_source: bool = False,
) -> SelfUpgradeVerifyResult:
    repo_text = _dv.judged_path_text(repo)
    lock_text = _dv.judged_path_text(lock_dir)
    if repo_text is None or lock_text is None:
        return _fail(["repo/lock_dir 路径不合法"])
    repo = Path(repo_text)
    lock_dir = Path(lock_text)
    check_source = _dv.judged_flag(check_source)

    manifest_path = lock_dir / "MANIFEST.json"
    current_path = lock_dir / "CURRENT"
    log_path = lock_dir / "STAMP-LOG.jsonl"
    files_path = lock_dir / "FILES.json"

    for path in (manifest_path, current_path, log_path, files_path):
        if not path.is_file():
            return _fail([f"缺少 {path}"])

    try:
        manifest_bytes = read_bounded_bytes(manifest_path, 16 * 1024 * 1024)
        manifest = json.loads(manifest_bytes.decode("utf-8-sig"))
    except (OSError, ValueError):
        return _fail(["MANIFEST.json 不是合法 JSON"])
    if not isinstance(manifest, dict):
        return _fail(["MANIFEST.json 不是对象"])
    manifest_seq = _dv.judged_seq(manifest.get("seq"))
    result = SelfUpgradeVerifyResult(
        ok=True,
        exit_code=EXIT_PASS,
        seq=manifest_seq,
        manifest_sha256=sha256_bytes(manifest_bytes),
        checked_at=utc_now(),
    )
    if manifest_seq is None:
        result.problems.append("MANIFEST.seq 不合法")

    # 1) CURRENT 与 MANIFEST 对得上
    current = read_json(current_path)
    if not current:
        result.problems.append("CURRENT 不是合法对象")
    if _dv.judged_seq(current.get("seq")) != manifest_seq:
        result.problems.append("CURRENT.seq 与 MANIFEST.seq 不一致")
    if _dv.judged_sha256(current.get("manifest_sha256")) != result.manifest_sha256:
        result.problems.append(
            "CURRENT.manifest_sha256 与实际 MANIFEST.json 哈希不一致")

    # 2) STAMP-LOG 哈希链
    prev = ""
    last_seq = None
    try:
        lines = read_bounded_text(log_path, encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        lines = []
        result.problems.append("STAMP-LOG 读不了")
    for idx, raw in enumerate(lines[:_MAX_ENTRIES], 1):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            result.problems.append(f"STAMP-LOG 第 {idx} 行不是合法 JSON")
            break
        if not isinstance(obj, dict):
            result.problems.append(f"STAMP-LOG 第 {idx} 行不是对象")
            break
        recorded = _dv.judged_sha256(obj.pop("line_sha256", "")) or ""
        try:
            recomputed = sha256_bytes(canonical_json(obj).encode("utf-8"))
        except (TypeError, ValueError):
            result.problems.append(f"STAMP-LOG 第 {idx} 行形状不合法")
            break
        if recorded != recomputed:
            result.problems.append(f"STAMP-LOG 第 {idx} 行被改动")
        if _dv.judged_sha256(obj.get("prev")) not in (prev, None) or (
                prev and obj.get("prev") != prev) or (
                not prev and obj.get("prev") not in ("", None)):
            result.problems.append(
                f"STAMP-LOG 第 {idx} 行 prev 与上一行不衔接（链断）")
        prev = recorded or recomputed
        last_seq = _dv.judged_seq(obj.get("seq"))
    if last_seq != manifest_seq:
        result.problems.append("STAMP-LOG 链尾 seq 与 MANIFEST.seq 不一致")

    # 3) 逐文件哈希
    files_spec = read_json(files_path)
    modes: dict[str, str] = {}
    raw_files = files_spec.get("files")
    if not isinstance(raw_files, list):
        result.problems.append("FILES.json files 不是列表")
        raw_files = []
    for entry in raw_files[:_MAX_ENTRIES]:
        if not isinstance(entry, dict):
            result.problems.append("FILES.json 条目不是对象")
            continue
        rel = _dv.judged_rel_path(entry.get("target"))
        if rel is None:
            result.problems.append("FILES.json 条目 target 不合法")
            continue
        modes[rel] = _dv.judged_mode(entry.get("mode", "exact"))

    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        result.problems.append("MANIFEST.entries 为空或不是列表")
        entries = entries if isinstance(entries, list) else []

    judged_entries: list[dict[str, Any]] = []
    for entry in entries[:_MAX_ENTRIES]:
        if not isinstance(entry, dict):
            result.problems.append("MANIFEST 条目不是对象")
            continue
        target = _dv.judged_rel_path(entry.get("target"))
        if target is None:
            result.problems.append("MANIFEST 条目 target 不合法或穿越")
            continue
        expected_sha = _dv.judged_sha256(entry.get("sha256"))
        if expected_sha is None:
            result.problems.append(f"{target} sha256 不合法")
            continue
        mode = _dv.judged_mode(entry.get("mode") or modes.get(target, "exact"))
        judged_entries.append({
            "target": target, "mode": mode, "sha256": expected_sha,
            "source": entry.get("source"),
        })
        path = _dv.contained_file(lock_dir, target)
        if path is None:
            result.problems.append(f"缺少盖章副本 {target}")
            continue
        try:
            actual_raw = read_bounded_bytes(path)
        except OSError:
            result.problems.append(f"盖章副本读不了 {target}")
            continue
        actual = normalize_content(target, mode, actual_raw)
        actual_sha = sha256_bytes(actual)
        if actual_sha == expected_sha:
            continue

        failure = FileFailure(
            target=target,
            expected_sha256=expected_sha,
            actual_sha256=actual_sha,
        )
        commit = manifest.get("source_commit")
        expected_raw = git_show(
            repo, commit if isinstance(commit, str) else "", target)
        if expected_raw is not None:
            expected = normalize_content(target, mode, expected_raw)
            failure.added, failure.removed, failure.changed_lines = \
                _diff_report(expected, actual)
        else:
            failure.diff_unavailable = True
        result.failures.append(failure)
        result.problems.append(
            f"{target} 哈希不一致（期望 {expected_sha[:12]}…，"
            f"实际 {actual_sha[:12]}…）"
        )

    # 4) 可选：源码漂移（提醒 Boss 换章，不阻塞）
    if check_source:
        for entry in judged_entries:
            if entry["mode"] == "derived" or entry["source"] is None:
                continue
            source = _dv.judged_rel_path(entry["source"])
            if source is None:
                result.source_drift.append("源码路径不合法或穿越（该换章了）")
                continue
            source_path = _dv.contained_file(repo, source)
            if source_path is None:
                result.source_drift.append(f"{source}（源码缺失）")
                continue
            try:
                source_raw = read_bounded_bytes(source_path)
            except OSError:
                result.source_drift.append(f"{source}（源码读不了）")
                continue
            source_sha = sha256_bytes(normalize_content(
                entry["target"], entry["mode"], source_raw))
            if source_sha != entry["sha256"]:
                result.source_drift.append(
                    f"{source} 与盖章副本不一致（该换章了）")

    if result.problems:
        result.ok = False
        result.exit_code = EXIT_DIFF
    elif result.source_drift:
        # 漂移只提醒，不判 FAIL；但让调用方知道不是「完全一致」。
        result.exit_code = EXIT_NOT_VERIFIED
    result.__post_init__()
    # __post_init__ 判定旗标/退出码，不改上面已定的 ok/exit 语义
    return result
