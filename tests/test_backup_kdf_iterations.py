import json

import pytest

from src.cli import backup_commands as bc


def test_new_archive_uses_600k(tmp_path):
    blob = bc._seal_archive(b"hello", password="pw123456", header={})
    doc = json.loads(blob)
    assert doc["kdf"]["iterations"] == 600_000
    p = tmp_path / "a.lhbak"; p.write_bytes(blob)
    assert bc._open_archive(p, password="pw123456") == b"hello"


def test_legacy_200k_archive_still_opens(tmp_path, monkeypatch):
    monkeypatch.setattr(bc, "_KDF_ITERATIONS", 200_000)
    monkeypatch.setattr(bc._derive_key, "__defaults__", (200_000,))
    blob = bc._seal_archive(b"legacy", password="pw123456", header={})
    monkeypatch.setattr(bc, "_KDF_ITERATIONS", 600_000)
    p = tmp_path / "old.lhbak"; p.write_bytes(blob)
    assert bc._open_archive(p, password="pw123456") == b"legacy"


@pytest.mark.parametrize("bad", [1, 99_999, 2_000_001, "600000", True])
def test_tampered_iterations_rejected(tmp_path, bad):
    blob = bc._seal_archive(b"x", password="pw123456", header={})
    doc = json.loads(blob); doc["kdf"]["iterations"] = bad
    p = tmp_path / "bad.lhbak"; p.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        bc._open_archive(p, password="pw123456")
