"""packaging-check 20261227: build manifest/release gate fail-closed."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bi = _load("packaging_build_info_guard", "packaging/build_info.py")
SECRET = "sk-" + "a" * 24


def _app(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    (app / "a.txt").write_text("hi", encoding="utf-8")
    return app


def test_manifest_tamper_dup_empty_garbage_fail(tmp_path):
    app = _app(tmp_path)
    with pytest.raises(bi.BuildInfoError):
        bi.write_manifest(app, app / "build-manifest.json",
                          {"api_key": SECRET})
    bi.write_manifest(app, app / "build-manifest.json", {"version": "1"})
    assert bi.verify_manifest(app, app / "build-manifest.json")["file_count"] == 1
    doc = json.loads((app / "build-manifest.json").read_text())
    doc["digest"] = "0" * 64
    doc["file_count"] = 999
    doc["total_bytes"] = 999
    doc["files"][0]["bytes"] = 999
    doc["files"].append(dict(doc["files"][0]))
    (app / "build-manifest.json").write_text(json.dumps(doc))
    with pytest.raises(bi.BuildInfoError):
        bi.verify_manifest(app, app / "build-manifest.json")
    for raw in ('{"schema":1,"files":[]}',
                '{"schema":1,"files":"abc"}',
                '{"schema":1,"files":[{"path":["x"],"bytes":1,'
                '"sha256":"' + "a" * 64 + '"}]}',
                '{"schema":1,"schema":1,"files":[]}'):
        (app / "build-manifest.json").write_text(raw)
        with pytest.raises(bi.BuildInfoError):
            bi.verify_manifest(app, app / "build-manifest.json")


def test_manifest_symlink_and_out_link_not_followed(tmp_path):
    app = _app(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("OUT", encoding="utf-8")
    (app / "link.txt").symlink_to(outside)
    with pytest.raises(bi.BuildInfoError):
        bi.write_manifest(app, app / "build-manifest.json")
    (app / "link.txt").unlink()
    target = tmp_path / "target.json"
    target.write_text("ORIG", encoding="utf-8")
    (app / "out.json").symlink_to(target)
    bi.write_manifest(app, app / "out.json")
    assert target.read_text() == "ORIG"
    assert not (app / "out.json").is_symlink()


def _release(tmp_path, artifacts, **over):
    rel = tmp_path / "rel"
    rel.mkdir(exist_ok=True)
    (rel / "a.exe").write_bytes(b"E")
    man = {
        "schema": bi.RELEASE_MANIFEST_SCHEMA, "version": "1.0",
        "commit": "a" * 40, "branch": "integration/jarvis-2.0",
        "build_time_utc": "2026-12-27T00:00:00Z",
        "migration_revision": "r1",
        "frontend": {"sha256": "b" * 64, "single_file_sha256": "c" * 64},
        "artifacts": artifacts,
        "acceptance": {"status": "accepted", "by": "Hughes",
                       "date": "2026-12-27"},
        "test_status": {"ci_run": "1", "full_regression": "ok",
                        "smoke": "ok", "windows_install_e2e": "ok"},
    }
    man.update(over)
    (rel / "manifest.json").write_text(json.dumps(man))
    return rel


def test_release_traversal_empty_container_dupkey_fail(tmp_path):
    sha = hashlib.sha256(b"E").hexdigest()
    good = [{"file": "a.exe", "bytes": 1, "sha256": sha, "signed": False}]
    assert bi.verify_release_dir(_release(tmp_path, good))["artifacts"] == 1
    (tmp_path / "evil.exe").write_bytes(b"E")
    for arts in ([{"file": "../evil.exe", "sha256": sha}], [], good * 2,
                 [{"file": "a.exe", "bytes": 999, "sha256": sha}],
                 [{"file": "a.exe", "sha256": "zz"}]):
        with pytest.raises(bi.BuildInfoError):
            bi.verify_release_dir(_release(tmp_path, arts))
    rel = _release(tmp_path, good,
                   acceptance={"status": "accepted", "by": ["x"],
                               "date": {"d": 1}},
                   test_status={"ci_run": ["1"], "full_regression": 1,
                                "smoke": True, "windows_install_e2e": {"x": 1}})
    with pytest.raises(bi.BuildInfoError):
        bi.verify_release_dir(rel)
    rel = _release(tmp_path, good)
    raw = (rel / "manifest.json").read_text().replace(
        '"status": "accepted"', '"status": "pending", "status": "accepted"')
    (rel / "manifest.json").write_text(raw)
    with pytest.raises(bi.BuildInfoError):
        bi.verify_release_dir(rel)


def test_release_manifest_inputs_judged(tmp_path):
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "a.exe").write_bytes(b"E")
    build = {"version": "1.0", "commit": "a" * 40,
             "branch": "integration/jarvis-2.0",
             "build_time_utc": "2026-12-27T00:00:00Z",
             "migration_revision": "r1",
             "frontend": {"sha256": "b" * 64,
                          "single_file_sha256": "c" * 64}}
    out = bi.release_manifest(build, rel, artifact_names=["a.exe"])
    assert out["artifacts"][0]["file"] == "a.exe"
    for names in (["../evil.exe"], ["a.exe", "a.exe"], [], "a.exe"):
        with pytest.raises(bi.BuildInfoError):
            bi.release_manifest(build, rel, artifact_names=names)
    for bad in ({"version": [SECRET]}, {"version": "1", "frontend": "x"},
                {"version": "1", "commit": "zz"}):
        with pytest.raises(bi.BuildInfoError):
            bi.release_manifest(bad, rel, artifact_names=["a.exe"])
    with pytest.raises(bi.BuildInfoError):
        bi.release_manifest(build, rel, artifact_names=["a.exe"],
                            acceptance_status="accepted-ish")


def test_ui2_icons_and_version_shapes(tmp_path):
    repo = tmp_path / "repo"
    (repo / "ui2-workbench").mkdir(parents=True)
    (repo / "ui2-workbench" / "manifest.webmanifest").write_text(
        json.dumps({"icons": "abc"}))
    report = bi.ui2_asset_report(repo)
    assert any("manifest" in m for m in report["missing"])
    (repo / "ui2-workbench" / "manifest.webmanifest").write_text(
        json.dumps({"icons": [{"src": "../../outside.txt"}]}))
    report = bi.ui2_asset_report(repo)
    assert any("图标" in m for m in report["missing"])
    (repo / "src").mkdir()
    (repo / "src" / "version.py").write_text(
        'APP_VERSION = "1.0"\nAPP_VERSION = "9.9"\n')
    with pytest.raises(bi.BuildInfoError):
        bi.repo_version(repo)
