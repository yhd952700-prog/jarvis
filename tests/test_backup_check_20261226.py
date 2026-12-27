"""backup-check guard: restic/disaster/bundle residual shapes fail-closed."""
import hashlib
import json

import pytest


def _mock_restic(monkeypatch, seen=None):
    from src.backup import restic_engine as re_

    monkeypatch.setattr(re_, "restic_binary", lambda: "/bin/true")

    def fake_run(binary, repo, seed, args):
        if seen is not None:
            seen["args"] = args

        class P:
            returncode = 0
            stderr = ""
            stdout = '{"message_type":"summary","snapshot_id":"abc123"}'

        return P()

    monkeypatch.setattr(re_, "_run", fake_run)
    return re_


def test_restic_empty_or_traversal_manifest_never_ok(tmp_path, monkeypatch):
    re_ = _mock_restic(monkeypatch)
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    digest = hashlib.sha256(b"secret").hexdigest()
    for manifest in ({}, {"../outside.txt": digest},
                     {str(outside): digest}, {"a.txt": "not-a-hash"},
                     {"a.txt": {"token": "sekret"}}):
        with pytest.raises(ValueError):
            re_.restic_restore_verify(
                tmp_path / "repo", b"x" * 32, "abc123",
                tmp_path / "tgt", manifest)


def test_restic_bare_string_source_is_one_path(tmp_path, monkeypatch):
    seen = {}
    re_ = _mock_restic(monkeypatch, seen)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "config").write_text("x")
    re_.restic_backup(repo, b"x" * 32, "/tmp/data")
    assert seen["args"] == ["backup", "--json", "/tmp/data"]
    for bad in ([], [{"token": "sekret"}], {"token": "sekret"}, ""):
        with pytest.raises(ValueError):
            re_.restic_backup(repo, b"x" * 32, bad)
    with pytest.raises(ValueError):
        re_.restic_backup({"token": "sekret"}, b"x" * 32, [tmp_path])


def test_disaster_non_dict_payload_not_fake_success(tmp_path):
    from src.sre.disaster.backup import (
        DisasterBackupManager, RecoveryManager, compute_integrity_hash)

    mgr = DisasterBackupManager(backup_dir=str(tmp_path))
    for payload, snapshot in ((["x"], {}), ({}, "nope"),
                              ({"v": float("nan")}, {}),
                              ({"v": object()}, {})):
        with pytest.raises(ValueError):
            mgr.create_backup(payload=payload, resource_snapshot=snapshot)
        with pytest.raises(ValueError):
            compute_integrity_hash(payload, snapshot)
    # hand-written file whose hash matches a non-dict payload still refuses
    doc = {"payload": ["x"], "resource_snapshot": {},
           "integrity_hash": hashlib.sha256(json.dumps(
               {"payload": ["x"], "resource_snapshot": {}},
               sort_keys=True).encode()).hexdigest()[:16]}
    (tmp_path / "backup_hand.json").write_text(json.dumps(doc))
    outcome = RecoveryManager(backup_dir=str(tmp_path)).restore("hand")
    assert outcome.success is False


def test_disaster_id_and_dir_garbage_fail_closed(tmp_path):
    from src.sre.disaster.backup import RecoveryManager

    mgr = RecoveryManager(backup_dir=str(tmp_path))
    for bad_id in ("../outside", "x/../../outside", {"token": "sekret"},
                   "", "a/b"):
        outcome = mgr.restore(bad_id)
        assert outcome.success is False
        assert "sekret" not in (outcome.error or "")
        assert outcome.backup_id == ""
    with pytest.raises(ValueError):
        RecoveryManager(backup_dir={"token": "sekret"})
    # container integrity hash never rides into the error text
    (tmp_path / "backup_bad.json").write_text(json.dumps(
        {"payload": {}, "resource_snapshot": {},
         "integrity_hash": {"token": "sekret"}}))
    outcome = mgr.restore("bad")
    assert outcome.success is False
    assert "sekret" not in (outcome.error or "")


def test_bundle_password_and_payload_shapes():
    from src.kernels.identity._backup import (
        BundleError, bundle_id_of, decrypt_bundle, encrypt_bundle)

    for bad_pw in ({"token": "sekret-password"}, 12345678, None):
        with pytest.raises(BundleError):
            encrypt_bundle({"a": 1}, bad_pw)
    for bad_payload in ({"v": object()}, {"v": float("nan")},
                        {1: "x"}, ["x"]):
        with pytest.raises(BundleError):
            encrypt_bundle(bad_payload, "password123")
    sealed = encrypt_bundle({"a": 1}, "password123")
    with pytest.raises(BundleError):
        decrypt_bundle(sealed, {"token": "sekret"})
    with pytest.raises(BundleError):
        bundle_id_of(["x"])
    with pytest.raises(BundleError):
        bundle_id_of({"bundle_id": {"token": "sekret"}})
    assert bundle_id_of(sealed) == sealed["bundle_id"]


def test_bundle_iterations_header_honoured_and_judged():
    from src.kernels.identity._backup import (
        BundleError, decrypt_bundle, encrypt_bundle)

    sealed = encrypt_bundle({"a": 1}, "password123")
    assert sealed["kdf"]["iterations"] == 600_000
    # tampered / float / string iterations never silently derive at 200k
    for bad in (100_000, 200_000.9, "600000", True):
        tampered = dict(sealed)
        tampered["kdf"] = dict(sealed["kdf"], iterations=bad)
        with pytest.raises(BundleError):
            decrypt_bundle(tampered, "password123")


def test_bundle_seal_same_path_and_empty_file(tmp_path):
    from src.kernels.identity._backup import (
        BundleError, encrypt_bundle_file, seal_bundle_to_file)

    src = tmp_path / "payload.json"
    src.write_text('{"a": 1}')
    with pytest.raises(BundleError):
        seal_bundle_to_file(str(src), "password123", str(src))
    assert src.read_text() == '{"a": 1}'
    empty = tmp_path / "empty.json"
    empty.write_text("")
    with pytest.raises(BundleError):
        encrypt_bundle_file(str(empty), "password123")
    with pytest.raises(BundleError):
        seal_bundle_to_file(str(empty), "password123",
                            str(tmp_path / "out.json"))


def test_bundle_old_200k_bundle_still_decrypts(monkeypatch):
    from src.kernels.identity import _backup

    monkeypatch.setattr(_backup, "KDF_ITERATIONS", 200_000)
    sealed = _backup.encrypt_bundle({"a": 1}, "password123")
    monkeypatch.setattr(_backup, "KDF_ITERATIONS", 600_000)
    assert sealed["kdf"]["iterations"] == 200_000
    assert _backup.decrypt_bundle(sealed, "password123") == {"a": 1}
