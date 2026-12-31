"""Filesystem-check-b guards (2026-12-28).

Probe-proven: tampering a bounded adapter's public ``root`` to
None read outside the root, an empty root silently fell back to
the default workspace root, garbage roots crashed, reading a
FIFO hung forever, overwriting a 0600/0755 file reset its mode,
stale-tmp cleanup deleted another writer's in-flight temp,
list echoed secret-shaped entry names, and shadow/extra params
keys rode beside the judged path.
"""
import os
import stat

import pytest

from src.ai.world_interface import FilesystemAdapter, WorldInterface, WorldRequest


def _req(action, path, content=None, extra=None):
    params = {"path": path}
    if content is not None:
        params["content"] = content
    if extra:
        params.update(extra)
    return WorldRequest(adapter="filesystem", action=action, params=params)


def test_root_tamper_and_garbage_never_unbound(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("OUT")
    adapter = FilesystemAdapter(root=str(root))
    adapter.root = None  # public tamper must not unbound it
    with pytest.raises(Exception):
        adapter.observe(_req("read", str(outside)))
    adapter.root = str(tmp_path)  # nor widen it
    with pytest.raises(Exception):
        adapter.observe(_req("read", str(outside)))
    for garbage in ("", "   ", 123, ["x"], b"/tmp"):
        bad = FilesystemAdapter(root=garbage)
        with pytest.raises(Exception):
            bad.observe(_req("read", "x.txt"))
        wi = WorldInterface([bad], actor="human")
        assert wi.authorize(_req("read", "x.txt")) is False
    # Legit bounded + unbounded construction still work.
    (root / "ok.txt").write_text("ok")
    assert FilesystemAdapter(root=str(root)).observe(
        _req("read", "ok.txt")) == "ok"


def test_read_non_regular_never_hangs(tmp_path):
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    adapter = FilesystemAdapter(root=str(tmp_path))
    with pytest.raises(Exception):
        adapter.observe(_req("read", "pipe"))
    with pytest.raises(Exception):
        adapter.observe(_req("read", "."))
    (tmp_path / "f.txt").write_text("x")
    with pytest.raises(Exception):
        adapter.observe(_req("list", "f.txt"))
    with pytest.raises(Exception):
        adapter.execute(_req("write", ".", "x"))
    with pytest.raises(Exception):
        adapter.execute(_req("write", "pipe", "x"))


def test_write_preserves_existing_mode(tmp_path):
    adapter = FilesystemAdapter(root=str(tmp_path))
    secret = tmp_path / "secret.txt"
    secret.write_text("old")
    os.chmod(secret, 0o600)
    adapter.execute(_req("write", "secret.txt", "new"))
    assert stat.S_IMODE(secret.stat().st_mode) == 0o600
    assert secret.read_text() == "new"
    script = tmp_path / "run.sh"
    script.write_text("x")
    os.chmod(script, 0o755)
    adapter.execute(_req("write", "run.sh", "y"))
    assert stat.S_IMODE(script.stat().st_mode) == 0o755


def test_stale_cleanup_never_deletes_fresh_tmp(tmp_path):
    adapter = FilesystemAdapter(root=str(tmp_path))
    inflight = tmp_path / "c.txt.other.tmp"
    inflight.write_text("inflight")
    adapter.execute(_req("write", "c.txt", "hi"))
    assert inflight.exists()


def test_list_masks_secret_entry_names(tmp_path):
    (tmp_path / "normal.txt").write_text("x")
    (tmp_path / "sk-1234567890abcdef.txt").write_text("x")
    adapter = FilesystemAdapter(root=str(tmp_path))
    entries = adapter.observe(_req("list", "."))
    assert "normal.txt" in entries
    assert not any("sk-1234" in name for name in entries)


def test_extra_shadow_params_refused(tmp_path):
    adapter = FilesystemAdapter(root=str(tmp_path))
    with pytest.raises(Exception):
        adapter.execute(_req("write", "e.txt", "x",
                             extra={"PATH": "/etc/passwd"}))
    assert not (tmp_path / "e.txt").exists()
    (tmp_path / "e.txt").write_text("x")
    with pytest.raises(Exception):
        adapter.observe(_req("read", "e.txt", extra={"content": "y"}))
    assert adapter.observe(_req("read", "e.txt")) == "x"
