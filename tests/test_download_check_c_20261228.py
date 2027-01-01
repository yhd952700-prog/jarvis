"""download-check-c guards: fetch manifest judging (2026-12-28)."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common import installer_value as iv  # noqa: E402

DATA = b"hello"
DIGEST = hashlib.sha256(DATA).hexdigest()
GOOD = {"source": "https://example.com/",
        "archives": {"windows_amd64": {"file": "a.zip", "sha256": DIGEST}}}


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "packaging" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Resp:
    def __init__(self, url="https://example.com/a.zip", data=DATA):
        self._url, self._data, self._pos = url, data, 0

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def geturl(self):
        return self._url

    def read(self, n=-1):
        if n < 0:
            n = len(self._data)
        chunk = self._data[self._pos:self._pos + n]
        self._pos += len(chunk)
        return chunk


def run_fetch(tmp_path, manifest, resp=None, staging=None):
    mod = load("fetch_restic")
    # mod.urllib.request is the process-global stdlib module:
    # assigning urlopen without restoring poisons every later
    # test in the shard (CI 53176648993: e2e fake-upstream read
    # this stub's b"hello" and died in json.loads).
    original = mod.urllib.request.urlopen
    mod.urllib.request.urlopen = lambda url, timeout=None: resp or Resp()
    try:
        mp = tmp_path / "m.json"
        mp.write_text(json.dumps(manifest))
        return mod.fetch("windows_amd64", staging or tmp_path / "stage", mp)
    finally:
        mod.urllib.request.urlopen = original


def test_good_manifest_stages(tmp_path):
    out = run_fetch(tmp_path, GOOD)
    assert out.read_bytes() == DATA
    assert iv.judged_fetch_entry(GOOD, "windows_amd64")["file"] == "a.zip"
    for name in ("restic-manifest.json", "agent-desktop-manifest.json"):
        man = json.loads((ROOT / "packaging" / name).read_text())
        for key in man["archives"]:
            assert iv.judged_fetch_entry(man, key) is not None, (name, key)


def test_source_and_file_judged(tmp_path):
    for src in ("http://example.com/", "file:///etc/",
                "https://user:pw@example.com/", "https://example.com/x#f",
                "https://example.com"):
        man = json.loads(json.dumps(GOOD)); man["source"] = src
        with pytest.raises(SystemExit):
            run_fetch(tmp_path, man)
    for f in ("../evil.zip", "/tmp/abs.zip", "sub/dir.zip", "..\\evil.zip",
              "CON.zip", "a.zip:ads", "a..zip", ".zip", "a.zip."):
        man = json.loads(json.dumps(GOOD))
        man["archives"]["windows_amd64"]["file"] = f
        with pytest.raises(SystemExit):
            run_fetch(tmp_path, man)


def test_sha_and_manifest_shape_judged(tmp_path):
    for sha in (DIGEST.upper(), "garbage", 123, None):
        man = json.loads(json.dumps(GOOD))
        man["archives"]["windows_amd64"]["sha256"] = sha
        with pytest.raises(SystemExit) as exc:
            run_fetch(tmp_path, man)
        assert "garbage" not in str(exc.value)
    for man in (["x"], {}, {"source": "https://e.com/",
                             "archives": {"windows_amd64": "x"}}):
        with pytest.raises(SystemExit):
            run_fetch(tmp_path, man)


def test_symlink_target_and_redirect_and_cap(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("ORIGINAL")
    staging = tmp_path / "stage"; staging.mkdir()
    (staging / "a.zip").symlink_to(outside)
    with pytest.raises(SystemExit):
        run_fetch(tmp_path, GOOD, staging=staging)
    assert outside.read_text() == "ORIGINAL"
    with pytest.raises(SystemExit):
        run_fetch(tmp_path, GOOD, resp=Resp(url="http://example.com/a.zip"))
    assert iv.read_bounded(Resp(data=b"x" * 10), cap=5) is None
    assert iv.read_bounded(Resp(data=b"abc"), cap=5) == b"abc"


def test_activepieces_judged(tmp_path, monkeypatch):
    mod = load("fetch_activepieces_runtime")
    lock = tmp_path / "package-lock.json"; lock.write_bytes(b"{}")
    man = {"lock_sha256": hashlib.sha256(b"{}").hexdigest(),
           "name": "x", "version": "1"}
    mp = tmp_path / "m.json"; mp.write_text(json.dumps(man))
    monkeypatch.setattr(mod.shutil, "which", lambda n: "/bin/true")
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: None)
    pkgdir = tmp_path / "node_modules/@activepieces/piece-http"
    pkgdir.mkdir(parents=True)
    (pkgdir / "package.json").write_text(json.dumps(["notdict"]))
    with pytest.raises(SystemExit):
        mod.fetch(tmp_path, mp)
    (pkgdir / "package.json").write_text(
        json.dumps({"name": "evil\nname", "version": "9"}))
    with pytest.raises(SystemExit) as exc:
        mod.fetch(tmp_path, mp)
    assert "evil" not in str(exc.value)
    (pkgdir / "package.json").write_text(
        json.dumps({"name": "x", "version": "1"}))
    assert mod.fetch(tmp_path, mp) == tmp_path
    (tmp_path / "node_modules/telemetry").mkdir()
    with pytest.raises(SystemExit):
        mod.fetch(tmp_path, mp)
    man["lock_sha256"] = "GARBAGE"; mp.write_text(json.dumps(man))
    with pytest.raises(SystemExit) as exc:
        mod.fetch(tmp_path, mp)
    assert "GARBAGE" not in str(exc.value)
