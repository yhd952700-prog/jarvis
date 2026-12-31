"""path_guard 试点负测：越界/逃逸/符号链接一律 fail-closed。"""
import os

import pytest

from src.ai.workspace import WorkspaceViolation
from src.common.path_guard import resolve_guarded


def test_inside_resolves(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    assert resolve_guarded("a.txt", str(tmp_path)) == str(
        (tmp_path / "a.txt").resolve())


def test_dotdot_escape_rejected(tmp_path):
    with pytest.raises(WorkspaceViolation):
        resolve_guarded("../outside.txt", str(tmp_path))


def test_absolute_outside_rejected(tmp_path):
    with pytest.raises(WorkspaceViolation):
        resolve_guarded("/etc/passwd", str(tmp_path))


def test_symlink_escape_rejected(tmp_path):
    outside = tmp_path.parent / "outside-target.txt"
    outside.write_text("secret")
    link = tmp_path / "link.txt"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlink unavailable")
    with pytest.raises(WorkspaceViolation):
        resolve_guarded("link.txt", str(tmp_path))


def test_empty_and_unc_rejected(tmp_path):
    with pytest.raises(WorkspaceViolation):
        resolve_guarded("", str(tmp_path))
    with pytest.raises(WorkspaceViolation):
        resolve_guarded("\\\\server\\share\\x", str(tmp_path))
