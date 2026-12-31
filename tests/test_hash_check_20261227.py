"""hash-check guards 20261227: empty/garbage expected hash never skips verify."""
import hashlib
import json

import pytest


def _row(sha):
    return {"id": "w1", "filename": "m.gguf", "format": "gguf",
            "size_bytes": 5, "sha256": sha, "source": {},
            "status": "partial", "space_id": None, "created_at": "t",
            "verified_at": None, "provider_id": None, "model_pk": None}


def test_hash_value_judgement():
    from src.common.hash_value import judged_sha256, sha256_matches
    good = "a" * 64
    assert judged_sha256(good) == good
    assert judged_sha256(good.upper()) == good
    for bad in ("", None, ["a"], True, 123, "a" * 63, "g" * 64, "a" * 65):
        assert judged_sha256(bad) is None
    assert sha256_matches(good, good.upper())
    assert not sha256_matches(good, "")
    assert not sha256_matches("", "")
    assert not sha256_matches(good, ["x"])


def test_weights_download_garbage_expected(tmp_path):
    from src.model_hub.weights import LocalWeightsManager, WeightsError
    mgr = LocalWeightsManager(root=tmp_path)
    for bad in (["a"], True, 123, "xyz"):
        with pytest.raises(WeightsError):
            mgr.download("https://example.com/x.gguf", "x.gguf",
                         expected_sha256=bad)


def test_weights_verify_empty_or_upper(tmp_path):
    from src.model_hub.weights import LocalWeightsManager
    mgr = LocalWeightsManager(root=tmp_path)
    (tmp_path / "m.gguf").write_bytes(b"hello")
    sha = hashlib.sha256(b"hello").hexdigest()
    for val, want in (("", "corrupt"), (None, "corrupt"),
                      (["x"], "corrupt"), (sha.upper(), "available"),
                      (sha, "available")):
        mgr._save([_row(val)])
        assert mgr.verify("w1")["status"] == want


def test_backup_payload_hash_required(tmp_path):
    from src.cli import backup_commands as bc
    blob = bc._seal_archive(b"hello", password="pw123456", header={})
    doc = json.loads(blob)
    for label, val in (("empty", ""), ("missing", None),
                       ("container", ["x"])):
        d = dict(doc)
        if val is None:
            d.pop("payload_sha256", None)
        else:
            d["payload_sha256"] = val
        p = tmp_path / f"{label}.lhbak"
        p.write_bytes(json.dumps(d).encode())
        with pytest.raises(ValueError):
            bc._open_archive(p, password="pw123456")
    d = dict(doc)
    d["payload_sha256"] = doc["payload_sha256"].upper()
    p = tmp_path / "upper.lhbak"
    p.write_bytes(json.dumps(d).encode())
    assert bc._open_archive(p, password="pw123456") == b"hello"


def test_file_hash_garbage_space(tmp_path, monkeypatch):
    import src.common.file_hash as fh
    calls = []
    monkeypatch.setattr(fh, "call", lambda *a, **k: calls.append((a, k)) or {})
    from src.common.file_hash import sha256_file
    from src.common.go_engine import GoEngineUnavailable
    f = tmp_path / "a.txt"
    f.write_text("x")
    for bad in (["s"], "", "  ", None, True, "a b", "a/b"):
        with pytest.raises(GoEngineUnavailable):
            sha256_file(f, space_id=bad)
    assert calls == []
