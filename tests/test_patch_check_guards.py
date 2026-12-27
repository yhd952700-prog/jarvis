"""patch-check guards: patcher shape/fidelity/atomic-batch judgement."""
import os
import pytest
from src.selfmod.errors import InvalidEdit
from src.selfmod.models import FileEdit
from src.selfmod.patcher import apply_edits, generate_diff, hash_text, read_text, render
from src.selfmod.paths import PathPolicy


def test_diff_fidelity_newline_crlf_empty(tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    pol = PathPolicy(tmp_path)
    diff, _ = generate_diff([FileEdit("a.txt", "hello\n")], pol, max_file_bytes=1000)
    assert diff and "a.txt" in diff
    (tmp_path / "a.txt").write_bytes(b"hello\nworld\n")
    diff, _ = generate_diff([FileEdit("a.txt", "hello\r\nworld\r\n")], pol, max_file_bytes=1000)
    assert diff and "\r" in diff
    diff, hashes = generate_diff([FileEdit("new.txt", "")], pol, max_file_bytes=1000)
    assert diff and "new.txt" in diff and hashes == {"new.txt": None}


def test_garbage_shapes_refuse_not_crash(tmp_path):
    (tmp_path / "a.txt").write_text("hello world")
    pol = PathPolicy(tmp_path)
    for edits, kw in [(None, {}), ("abc", {}), ([FileEdit("a.txt", "x")], {"max_file_bytes": "banana"}),
                      ([FileEdit("a.txt", "x")], {"max_file_bytes": True}),
                      ([FileEdit("a.txt", "x")], {"max_file_bytes": 1000, "max_diff_bytes": "banana"})]:
        kw.setdefault("max_file_bytes", 1000)
        with pytest.raises(InvalidEdit):
            generate_diff(edits, pol, **kw)
    with pytest.raises(InvalidEdit):
        hash_text(["x"])
    out = render({"id": ["x"], "status": {"a": 1}, "title": ["t"], "rationale": 123,
                  "test_command": "rm -rf", "diff": ["d"]})
    assert "['x']" not in out and "rm -rf" not in out


def test_apply_batch_prevalidated_no_partial(tmp_path):
    pol = PathPolicy(tmp_path)
    with pytest.raises(Exception):
        apply_edits(tmp_path, [FileEdit("c.txt", "done"), FileEdit("../evil.txt", "x")], pol)
    assert not (tmp_path / "c.txt").exists()
    with pytest.raises(InvalidEdit):
        apply_edits(tmp_path, [FileEdit("b.txt", "1"), FileEdit("b.txt", "2")], pol)
    assert not (tmp_path / "b.txt").exists()
    (tmp_path / "dir").mkdir()
    with pytest.raises(InvalidEdit):
        apply_edits(tmp_path, [FileEdit("dir", None)], pol)
    with pytest.raises(InvalidEdit):
        apply_edits(tmp_path, None, pol)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no fifo")
def test_read_text_fifo_refused_not_hang(tmp_path):
    os.mkfifo(tmp_path / "fifo")
    with pytest.raises(InvalidEdit):
        read_text(tmp_path / "fifo", max_bytes=10)
    with pytest.raises(InvalidEdit):
        read_text(tmp_path / "fifo", max_bytes="banana")
