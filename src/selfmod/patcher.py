"""Patch generation (diff) and application to a copy.

A proposal is a list of whole-file edits. The unified diff is generated with
``difflib`` from the *current* bytes on disk, which is what the human reviews.
Base hashes are stored so the service can refuse a stale proposal later.

Shape judgement lives in ``src.common.patch_value`` (patch-check
20261226): garbage edit lists/caps refuse instead of crashing, the
diff preserves line endings so newline-only/CRLF/empty-file changes
are visible to the reviewer, ``apply_edits`` pre-validates the whole
batch before touching the tree, and non-regular files (FIFO/device)
refuse instead of hanging.
"""

from __future__ import annotations

import difflib
import hashlib
import stat
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from src.common.atomic_write import atomic_write_bytes, atomic_write_text
from src.common.patch_value import (
    MAX_PATCH_BYTES,
    judged_cap,
    judged_command,
    judged_diff_text,
    judged_edits,
    judged_label,
    path_or_none,
)

from .errors import InvalidEdit
from .models import FileEdit
from .paths import PathPolicy


def read_text(path: Path, *, max_bytes: int) -> Optional[str]:
    cap = judged_cap(max_bytes)
    if cap is None:
        raise InvalidEdit("文件大小上限形状无效")
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    except (OSError, ValueError, TypeError) as exc:
        raise InvalidEdit(f"目标不可读：{path}") from exc
    if not stat.S_ISREG(info.st_mode):
        raise InvalidEdit(f"目标不是普通文件：{path}")
    if info.st_size > cap:
        raise InvalidEdit(
            f"文件过大，拒绝生成补丁（{info.st_size} > {cap} 字节）：{path}")
    try:
        with path.open("rb") as handle:
            raw = handle.read(cap + 1)
    except OSError as exc:
        raise InvalidEdit(f"目标不可读：{path}") from exc
    if len(raw) > cap:
        raise InvalidEdit(f"文件过大，拒绝生成补丁（>{cap} 字节）：{path}")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidEdit(f"文件不是 UTF-8 文本，拒绝自改：{path}") from exc


def hash_text(text: Optional[str]) -> Optional[str]:
    if text is None:
        return None
    if not isinstance(text, str):
        raise InvalidEdit("哈希文本形状无效")
    try:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    except UnicodeEncodeError as exc:
        raise InvalidEdit("哈希文本不是合法 UTF-8") from exc


def generate_diff(
    edits: Sequence[FileEdit],
    policy: PathPolicy,
    *,
    max_file_bytes: int,
    max_diff_bytes: int = 4 * 1024 * 1024,
) -> Tuple[str, Dict[str, Optional[str]]]:
    """Return ``(unified_diff_text, base_hashes)`` without touching the workspace."""
    rows = judged_edits(edits)
    file_cap = judged_cap(max_file_bytes)
    diff_cap = judged_cap(max_diff_bytes)
    if rows is None or file_cap is None or diff_cap is None:
        raise InvalidEdit("编辑项或大小上限形状无效")
    chunks: List[str] = []
    base_hashes: Dict[str, Optional[str]] = {}
    seen: set[str] = set()
    total = 0
    for edit in rows:
        rel = policy.normalise(edit.path)
        if rel in seen:
            raise InvalidEdit(f"同一路径被重复修改：{rel}")
        seen.add(rel)
        path = policy.workspace / rel
        old = read_text(path, max_bytes=file_cap)
        if old is None and edit.content is None:
            raise InvalidEdit(f"试图删除不存在的文件：{rel}")
        if edit.content is not None:
            if len(edit.content.encode("utf-8", "surrogatepass")) > file_cap:
                raise InvalidEdit(
                    f"新内容过大（>{file_cap} 字节），拒绝生成补丁：{rel}")
            try:
                edit.content.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise InvalidEdit(f"新内容不是合法 UTF-8：{rel}") from exc
        base_hashes[rel] = hash_text(old)
        # keepends: newline-only and CRLF changes must be visible in
        # the diff a human reviews, never an empty chunk.
        diff_lines = difflib.unified_diff(
            (old or "").splitlines(True),
            (edit.content or "").splitlines(True),
            fromfile=f"a/{rel}" if old is not None else "/dev/null",
            tofile=f"b/{rel}" if edit.content is not None else "/dev/null",
            lineterm="\n",
        )
        text = "".join(diff_lines)
        if not text and old != edit.content:
            # Empty-file create/delete: no lines to diff, but the
            # change itself must still show in review.
            text = (f"--- {'a/' + rel if old is not None else '/dev/null'}\n"
                    f"+++ {'b/' + rel if edit.content is not None else '/dev/null'}\n")
        total += len(text.encode("utf-8", "surrogatepass"))
        if total > diff_cap:
            raise InvalidEdit(f"补丁过大（>{diff_cap} 字节），拒绝生成")
        chunks.append(text)
    return "".join(chunk for chunk in chunks if chunk), base_hashes


def render(proposal) -> str:
    def value(key, default=None):
        if isinstance(proposal, dict):
            return proposal.get(key, default)
        return getattr(proposal, key, default)

    status = value("status")
    status_text = judged_label(getattr(status, "value", status), "未知状态")
    header = [
        f"提案 {judged_label(value('id'), '未知')} [{status_text}]",
        f"标题：{judged_label(value('title'), '未命名')}",
        f"理由：{judged_label(value('rationale'), '未填写')}",
        f"测试命令：{judged_command(value('test_command'))}",
        "",
    ]
    return "\n".join(header) + judged_diff_text(value("diff", ""))


def apply_edits(
    tree_root: Path,
    edits: Iterable[FileEdit],
    policy: PathPolicy,
) -> List[str]:
    """Apply edits atomically inside ``tree_root`` (never the real workspace here).

    The whole batch is pre-validated (shape, path policy, duplicate
    paths, directory/symlink/non-regular targets, blocked parents)
    before anything is touched, originals are snapshotted, and a
    write failure mid-batch rolls the applied prefix back, so neither
    an illegal edit nor an IO failure leaves a half-patched tree
    (patch-check-b).
    """
    rows = judged_edits(edits)
    root = path_or_none(tree_root)
    blocked = getattr(policy, "blocked_prefixes", None)
    if rows is None or root is None or blocked is None:
        raise InvalidEdit("编辑项/目标树/路径策略形状无效")
    copy_policy = PathPolicy(root, blocked_prefixes=blocked)
    # (rel, target, content, original bytes or None when absent)
    plan: List[Tuple[str, Path, Optional[str], Optional[bytes]]] = []
    seen: set[str] = set()
    for edit in rows:
        rel = copy_policy.normalise(edit.path)
        if rel in seen:
            raise InvalidEdit(f"同一路径被重复修改：{rel}")
        seen.add(rel)
        target = copy_policy.workspace / rel
        if target.is_symlink():
            raise InvalidEdit(f"目标是符号链接，拒绝自改：{rel}")
        try:
            info = target.lstat()
        except FileNotFoundError:
            info = None
        except OSError as exc:
            raise InvalidEdit(f"目标不可读：{rel}") from exc
        original: Optional[bytes] = None
        if info is not None:
            if not stat.S_ISREG(info.st_mode):
                raise InvalidEdit(f"目标不是普通文件：{rel}")
            if info.st_size > MAX_PATCH_BYTES:
                raise InvalidEdit(f"目标过大，拒绝自改：{rel}")
            try:
                with target.open("rb") as handle:
                    original = handle.read(MAX_PATCH_BYTES + 1)
            except OSError as exc:
                raise InvalidEdit(f"目标不可读：{rel}") from exc
            if len(original) > MAX_PATCH_BYTES:
                raise InvalidEdit(f"目标过大，拒绝自改：{rel}")
        # An existing non-directory ancestor can never be written
        # through; refuse before touching anything.
        ancestor = target.parent
        while ancestor != copy_policy.workspace and copy_policy.workspace in ancestor.parents:
            if ancestor.is_symlink() or (ancestor.exists() and not ancestor.is_dir()):
                raise InvalidEdit(f"目标父路径不是目录：{rel}")
            ancestor = ancestor.parent
        if edit.content is not None:
            try:
                edit.content.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise InvalidEdit(f"新内容不是合法 UTF-8：{rel}") from exc
        plan.append((rel, target, edit.content, original))
    applied: List[Tuple[Path, Optional[bytes]]] = []
    try:
        for rel, target, content, original in plan:
            if content is None:
                target.unlink(missing_ok=True)
            else:
                atomic_write_text(target, content)
            applied.append((target, original))
    except BaseException:
        for target, original in reversed(applied):
            try:
                if original is None:
                    target.unlink(missing_ok=True)
                else:
                    atomic_write_bytes(target, original)
            except Exception:
                pass  # best-effort rollback; original failure propagates
        raise
    return [rel for rel, _target, _content, _original in plan]
