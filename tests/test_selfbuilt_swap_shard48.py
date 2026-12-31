import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/common/temp_sweep.py"


def test_temp_sweep_stamp_uses_atomic_write_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_json" in text
    body = text.split("def _write_stamp")[1].split("\ndef ")[0]
    body = "\n".join(l for l in body.splitlines() if not l.strip().startswith("#"))
    assert "mkstemp" not in body
    assert "os.replace" not in body
    assert "json.dump" not in body


def test_temp_sweep_stamp_roundtrip_symlink_not_followed(tmp_path):
    from src.common import temp_sweep

    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    stamp = tmp_path / "deep" / "temp-sweep.stamp.json"
    stamp.parent.mkdir()
    os.symlink(victim, stamp)
    temp_sweep._write_stamp(str(stamp), "/tmp/x", 12345)
    assert victim.read_text(encoding="utf-8") == "keep"
    payload = json.loads(stamp.read_text(encoding="utf-8"))
    assert payload["temp_dir"] == "/tmp/x"
    assert payload["mtime_ns"] == 12345
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(stamp).st_mode) == 0o600
