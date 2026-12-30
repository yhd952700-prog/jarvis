import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/ai/world_interface.py"


def test_world_write_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_text" in text
    assert "os.replace" not in text
    assert "uuid.uuid4" not in text
    assert "glob.glob" not in text


def test_world_write_roundtrip_mode_and_nonregular_refused(tmp_path):
    from src.ai.world_interface import FilesystemAdapter, WorldRequest

    def req(path, content):
        return WorldRequest(adapter="filesystem", action="write",
                            params={"path": path, "content": content})

    adapter = FilesystemAdapter(root=str(tmp_path), actor="human")
    target = tmp_path / "deep" / "note.txt"
    for i in range(50):
        out = adapter.execute(req("deep/note.txt", f"v{i}"))
        assert out["written"] == str(target)
        assert target.read_text(encoding="utf-8") == f"v{i}"
    if os.name == "posix":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
        os.chmod(target, 0o755)
        adapter.execute(req("deep/note.txt", "exec"))
        assert stat.S_IMODE(target.stat().st_mode) == 0o755
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    try:
        adapter.execute(req("pipe", "evil"))
        raise AssertionError("fifo write must refuse")
    except ValueError:
        pass
