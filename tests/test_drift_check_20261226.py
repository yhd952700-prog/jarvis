"""drift-check 20261226 guards: selfupgrade source_drift/manifest shapes."""
import json
from pathlib import Path

from src.selfupgrade.manifest import (
    canonical_json, normalize_content, relaxed_version_test, sha256_bytes,
    verify_manifest,
)
from src.selfupgrade.models import (
    FileFailure, SelfUpgradeGateResult, SelfUpgradeVerifyResult, SmokeResult,
)

SECRET = "SECRET-TOKEN-VALUE"


def _lock(root: Path, manifest, *, current=None, log=None, files=None,
          stamped=None):
    lock = root / "release-lock"
    lock.mkdir(parents=True, exist_ok=True)
    mb = json.dumps(manifest).encode()
    (lock / "MANIFEST.json").write_bytes(mb)
    if current is None:
        seq = manifest.get("seq") if isinstance(manifest, dict) else None
        current = {"seq": seq, "manifest_sha256": sha256_bytes(mb)}
    (lock / "CURRENT").write_text(json.dumps(current))
    if log is None:
        seq = manifest.get("seq") if isinstance(manifest, dict) else None
        body = {"seq": seq, "prev": ""}
        body["line_sha256"] = sha256_bytes(canonical_json(body).encode())
        log = canonical_json(body) + "\n"
    (lock / "STAMP-LOG.jsonl").write_text(log)
    (lock / "FILES.json").write_text(
        json.dumps(files if files is not None else {"files": []}))
    for name, content in (stamped or {}).items():
        p = lock / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    return lock


def _good(**entry):
    base = {"target": "a.txt", "sha256": sha256_bytes(b"hello"),
            "source": "src/a.txt"}
    base.update(entry)
    return {"seq": 1, "entries": [base]}


def test_valid_drift_only_exit_not_verified(tmp_path):
    lock = _lock(tmp_path, _good(), stamped={"a.txt": b"hello"})
    (tmp_path / "src").mkdir()
    (tmp_path / "src/a.txt").write_bytes(b"changed")
    r = verify_manifest(tmp_path, lock, check_source=True)
    assert r.ok is True and r.exit_code == 3 and len(r.source_drift) == 1
    r2 = verify_manifest(tmp_path, lock, check_source="false")
    assert r2.source_drift == [] and r2.exit_code == 0


def test_garbage_manifest_shapes_no_crash_no_ride(tmp_path):
    cases = [
        [], "x", {"seq": {"token": SECRET}, "entries": []},
        {"seq": 1, "entries": "abc"}, {"seq": 1, "entries": ["abc"]},
        {"seq": 1, "entries": [{"target": {"token": SECRET},
                                "sha256": sha256_bytes(b"hello")}]},
        {"seq": 1, "entries": [{"target": "a.txt",
                                "sha256": {"token": SECRET}}]},
    ]
    for i, man in enumerate(cases):
        root = tmp_path / str(i)
        root.mkdir()
        lock = _lock(root, man, stamped={"a.txt": b"hello"})
        r = verify_manifest(root, lock, check_source=True)
        assert r.ok is False and r.exit_code != 0
        assert SECRET not in json.dumps(r.to_dict())


def test_garbage_current_log_files_no_crash_no_ride(tmp_path):
    variants = [
        {"current": ["x"]},
        {"log": '["x"]\n'},
        {"log": json.dumps({"seq": 1, "prev": "",
                            "line_sha256": {"token": SECRET}}) + "\n"},
        {"files": {"files": ["abc"]}},
        {"files": {"files": [{"target": {"token": SECRET}}]}},
        {"files": []},
    ]
    for i, kw in enumerate(variants):
        root = tmp_path / str(i)
        root.mkdir()
        lock = _lock(root, _good(), stamped={"a.txt": b"hello"}, **kw)
        r = verify_manifest(root, lock, check_source=True)
        assert r.ok is False
        assert SECRET not in json.dumps(r.to_dict())


def test_bad_json_and_utf8_are_problems_not_crashes(tmp_path):
    lock = _lock(tmp_path, _good(), stamped={"a.txt": b"hello"})
    (lock / "MANIFEST.json").write_text("{bad")
    r = verify_manifest(tmp_path, lock)
    assert r.ok is False and r.problems
    (lock / "MANIFEST.json").write_bytes(b"\xff\xfe{}")
    r = verify_manifest(tmp_path, lock)
    assert r.ok is False and r.problems


def test_target_and_source_traversal_never_read_outside(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"OUT")
    man = {"seq": 1, "entries": [{
        "target": "../outside.txt", "sha256": sha256_bytes(b"OUT")}]}
    lock = _lock(tmp_path, man)
    r = verify_manifest(tmp_path, lock, check_source=True)
    assert r.ok is False  # hash matches outside file, still refused

    root = tmp_path / "b"
    root.mkdir()
    # source escapes repo; its content matches sha, so a read would
    # report no drift. Judging must flag it instead.
    (tmp_path / "esc.txt").write_bytes(b"hello")
    lock = _lock(root, _good(source="../esc.txt"),
                 stamped={"a.txt": b"hello"})
    r = verify_manifest(root, lock, check_source=True)
    assert r.source_drift or r.problems
    assert r.exit_code != 0


def test_models_judge_garbage():
    r = SelfUpgradeVerifyResult(
        ok="false", exit_code="0", seq={"token": SECRET},
        manifest_sha256={"token": SECRET}, problems=[{"token": SECRET}],
        source_drift="abc", failures=[{"token": SECRET}])
    d = r.to_dict()
    assert d["ok"] is False and d["seq"] is None
    assert d["source_drift"] == ["abc"] and d["problems"] == []
    assert d["failures"] == [] and SECRET not in json.dumps(d)

    f = FileFailure(target={"token": SECRET}, expected_sha256=1,
                    actual_sha256=None, added=float("nan"),
                    changed_lines="abc", diff_unavailable="false")
    d = f.to_dict()
    assert d["target"] == "" and d["added"] == 0
    assert d["changed_lines"] == ["abc"] and d["diff_unavailable"] is False

    g = SelfUpgradeGateResult(name={"t": SECRET}, command="ls -la",
                              exit_code="0", status="banana",
                              duration_seconds=float("nan"),
                              output_tail={"t": SECRET})
    d = g.to_dict()
    assert d["command"] == "ls -la" and d["status"] == "not_verified"
    assert d["duration_seconds"] == 0.0 and SECRET not in json.dumps(d)

    s = SmokeResult(ok="false", exit_code=0, installed="false",
                    detail={"t": SECRET})
    d = s.to_dict()
    assert d["ok"] is False and d["installed"] is False and d["detail"] == ""


def test_helpers_judge_garbage():
    assert normalize_content({"t": SECRET}, "normalized", b"x") == b"x"
    assert normalize_content("installer/jarvis.iss", "normalized",
                             "text") == b""
    assert relaxed_version_test({"t": SECRET}) == ""
    r = verify_manifest({"t": SECRET}, Path("/tmp"))
    assert r.ok is False and SECRET not in json.dumps(r.to_dict())
