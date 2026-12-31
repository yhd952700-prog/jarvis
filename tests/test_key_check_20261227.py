"""key-check 20261227: integrity-key residual shapes fail closed."""
import json
import os

import pytest

from src.common.atomic_write import atomic_write_text as _atomic_write
from src.common.integrity_key import (
    _load_registry,
    _sign_untagged_rows,
    ensure_integrity_key,
    read_key_file_status,
)
from src.kernels.identity._persistence import (
    compute_row_tag,
    integrity_key,
    tag_matches,
)

ENV = "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY"
STRONG = "9f2c7a41b8e05d63c1a94f27e6b30d58"


def test_weak_env_and_legacy_keys_never_used(tmp_path, monkeypatch):
    monkeypatch.setenv(ENV, "x")
    got = ensure_integrity_key(data_dir=tmp_path / "a", announce=False)
    assert got != "x" and len(got) >= 32
    monkeypatch.delenv(ENV)
    cfg = tmp_path / "b" / "config"
    cfg.mkdir(parents=True)
    (cfg / "integrity.key").write_text("x")
    got = ensure_integrity_key(data_dir=tmp_path / "b", announce=False)
    assert got != "x" and len(got) >= 32
    # weak old file preserved aside, not silently overwritten
    assert list(cfg.glob("integrity.key.unreadable-*"))


def test_huge_legacy_key_not_returned(tmp_path, monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    cfg = tmp_path / "config"
    cfg.mkdir(parents=True)
    (cfg / "integrity.key").write_text("A" * 200_000)
    got = ensure_integrity_key(data_dir=tmp_path, announce=False)
    assert len(got) < 1000


def test_container_paths_neutral_no_secret_echo(tmp_path, monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    with pytest.raises(OSError) as exc:
        ensure_integrity_key(data_dir={"api_key": "SECRET"}, announce=False)
    assert "SECRET" not in str(exc.value)
    assert read_key_file_status({"api_key": "SECRET"}) == ("", "missing")
    got = ensure_integrity_key(
        data_dir=tmp_path, registry_path={"api_key": "SECRET"},
        announce=False)
    assert len(got) >= 32


def test_duplicate_registry_keys_refused_not_dropped(tmp_path):
    reg = tmp_path / "reg.json"
    reg.write_text(
        '{"humans":[{"id":"a"}],"humans":[{"id":"b"}]}')
    payload, rows = _load_registry(reg)
    assert payload is None and rows == []


def test_container_tag_not_signed_untagged_signed(tmp_path):
    reg = tmp_path / "reg.json"
    payload = {"humans": [
        {"id": "a", "integrity": {"api_key": "SECRET"}},
        {"id": "b"},
        {"id": "c", "integrity": "hmac-sha256:abc"},
    ]}
    reg.write_text(json.dumps(payload))
    signed = _sign_untagged_rows(reg, payload, STRONG)
    assert signed == 1
    assert payload["humans"][0]["integrity"] == {"api_key": "SECRET"}
    assert isinstance(payload["humans"][1]["integrity"], str)
    assert payload["humans"][2]["integrity"] == "hmac-sha256:abc"


def test_atomic_write_symlink_tmp_not_followed(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL")
    target = tmp_path / "out.json"
    tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    tmp.symlink_to(victim)
    _atomic_write(target, "PWNED")
    assert victim.read_text() == "ORIGINAL"
    assert target.read_text() == "PWNED"


def test_weak_key_never_signs_or_verifies(monkeypatch):
    monkeypatch.setenv(ENV, "x")
    assert integrity_key() == ""
    entry = {"principal": "a"}
    assert compute_row_tag(entry, "x") is None
    assert tag_matches(entry, "x", "hmac-sha256:abc") is False
    assert compute_row_tag(entry, STRONG)
