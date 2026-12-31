import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/kernels/retention/archival.py"


def test_cold_storage_put_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes(path, payload)" in text
    assert "shutil.move" not in text
    assert "uuid" not in text
    assert 'open(tmp, "wb")' not in text


def test_cold_storage_put_roundtrip_and_perm_preserved(tmp_path):
    from src.kernels.retention.archival import LocalFsColdStorage

    store = LocalFsColdStorage(str(tmp_path / "cold"))
    locator = store.put("record-1", b"\x00\xffpayload")
    assert locator.startswith("file://")
    assert store.get("record-1") == b"\x00\xffpayload"
    assert store.exists("record-1")
    stored = Path(locator[len("file://"):])
    os.chmod(stored, 0o644)
    store.put("record-1", b"second")
    assert store.get("record-1") == b"second"
    assert stored.stat().st_mode & 0o777 == 0o644
    assert store.delete("record-1")
    assert not store.exists("record-1")
