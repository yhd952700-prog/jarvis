import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/common/instance_lock.py"


def test_instance_lock_publish_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    body = text.split("def publish")[1].split("\n    def ")[0]
    assert "atomic_write_json" in body
    assert "os.replace" not in body
    assert "secrets" not in body
    assert "os.open" not in body


def test_instance_lock_publish_roundtrip_symlink_not_followed(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_INSTANCE_DIR", raising=False)
    from src.common.instance_lock import InstanceLock

    lock = InstanceLock(tmp_path)
    meta = tmp_path / "run" / "instance.json"
    meta.parent.mkdir(parents=True)
    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    os.symlink(victim, meta)
    for i in range(50):
        lock.publish(pid=1000 + i, url="http://127.0.0.1:8080", note=None)
        payload = json.loads(meta.read_text(encoding="utf-8"))
        assert payload["pid"] == 1000 + i
        assert "note" not in payload
    assert victim.read_text(encoding="utf-8") == "keep"
    assert lock.read_holder()["pid"] == 1049
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(meta).st_mode) == 0o600
