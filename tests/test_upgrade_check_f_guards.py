"""upgrade-check-f guard 20261228: selfupgrade policy/paths/preflight/rescue residual shapes fail-closed."""
import hashlib
import json

import pytest

from src.selfupgrade import paths, preflight, rescue
from src.selfupgrade.policy import Policy, PolicyError, load_policy

SECRET = "sk-" + "x" * 30
LOCK = {"lock_files": ["release-lock/policy.json"]}


def _policy_file(tmp_path, payload):
    lock = tmp_path / "lock"
    lock.mkdir(exist_ok=True)
    if isinstance(payload, str):
        (lock / "policy.json").write_text(payload, encoding="utf-8")
    else:
        (lock / "policy.json").write_text(json.dumps(payload), encoding="utf-8")
    return lock


def test_policy_direct_garbage_fail_closed(tmp_path, monkeypatch):
    p = Policy(auto_upgrade_enabled="false", require_boss_approval="false",
               package_refusal=dict(LOCK))
    assert p.auto_upgrade_enabled is False
    assert p.require_boss_approval is True
    assert Policy(require_boss_approval=False,
                  package_refusal=dict(LOCK)).require_boss_approval is False
    for kw in ({"max_consecutive_failures": True},
               {"max_consecutive_failures": "3"},
               {"smoke_port": True}, {"smoke_port": 0},
               {"stop_timeout_seconds": 60.5},
               {"target_install_dir": ["x"]},
               {"package_refusal": {"lock_files": ["../secret.txt"]}},
               {"package_refusal": {"lock_files": ["/etc/passwd"]}},
               {"package_refusal": {"lock_files": ["CON.txt"]}},
               {"package_refusal": {"lock_files": ["a:b"]}},
               {"package_refusal": {"lock_files": ["ok.txt", "OK.txt"]}},
               {"package_refusal": {"lock_files": ["x" * 5000]}},
               {"package_refusal": {"lock_files": ["a.txt"] * 300}}):
        with pytest.raises(PolicyError):
            Policy(package_refusal=dict(LOCK), **kw).validate() \
                if "package_refusal" not in kw else Policy(**kw).validate()
    dirty = Policy(package_refusal={"lock_files": ["a.txt"],
                                    "api_key": SECRET, "note": SECRET})
    assert SECRET not in json.dumps(dirty.to_dict())
    monkeypatch.setattr(paths, "TEST_INSTALL_ROOTS", (tmp_path,))
    monkeypatch.setattr(paths, "TEST_DATA_ROOTS", (tmp_path,))
    assert Policy(target_install_dir=str(tmp_path / "app"),
                  target_data_dir=str(tmp_path / "data"),
                  package_refusal=dict(LOCK)).validate() is None


def test_load_policy_dup_symlink_bounded_secret(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "TEST_INSTALL_ROOTS", (tmp_path,))
    monkeypatch.setattr(paths, "TEST_DATA_ROOTS", (tmp_path,))
    monkeypatch.setattr(paths, "LIVE_INSTALL_DIR", tmp_path / "live")
    monkeypatch.setattr(paths, "LIVE_DATA_DIR", tmp_path / "livedata")
    monkeypatch.setattr(paths, "LEGACY_LIVE_INSTALL_DIR", tmp_path / "no1")
    monkeypatch.setattr(paths, "LEGACY_LIVE_DATA_DIR", tmp_path / "no2")
    lock = _policy_file(
        tmp_path,
        '{"require_boss_approval": true, "require_boss_approval": false,'
        ' "package_refusal": {"lock_files": ["a.txt"]}}')
    with pytest.raises(PolicyError):
        load_policy(lock)
    lock = _policy_file(tmp_path, {
        "target_install_dir": str(tmp_path / "app"),
        "target_data_dir": str(tmp_path / "data"),
        "package_refusal": {"lock_files": ["a.txt"], "token": SECRET}})
    loaded = load_policy(lock)
    assert loaded.require_boss_approval is True
    assert SECRET not in json.dumps(loaded.to_dict())
    sym = tmp_path / "sym"
    sym.mkdir()
    (sym / "policy.json").symlink_to(lock / "policy.json")
    with pytest.raises(PolicyError):
        load_policy(sym)
    big = _policy_file(tmp_path, {
        "package_refusal": {"lock_files": ["a.txt"]}, "pad": "z" * 300000})
    with pytest.raises(PolicyError):
        load_policy(big)
    bad_dir = _policy_file(tmp_path, {
        "target_install_dir": 'D:\\JarvisTest"\ncalc',
        "package_refusal": {"lock_files": ["a.txt"]}})
    with pytest.raises((PolicyError, paths.UnsafeTargetError)):
        load_policy(bad_dir)


def test_safe_target_symlink_and_shadow_spellings(tmp_path, monkeypatch):
    live = tmp_path / "live"
    live.mkdir()
    test = tmp_path / "test"
    test.mkdir()
    data = tmp_path / "data"
    data.mkdir()
    link = test / "link"
    link.symlink_to(live, target_is_directory=True)
    monkeypatch.setattr(paths, "LIVE_INSTALL_DIR", live)
    monkeypatch.setattr(paths, "LIVE_DATA_DIR", tmp_path / "livedata")
    monkeypatch.setattr(paths, "LEGACY_LIVE_INSTALL_DIR", tmp_path / "no1")
    monkeypatch.setattr(paths, "LEGACY_LIVE_DATA_DIR", tmp_path / "no2")
    monkeypatch.setattr(paths, "TEST_INSTALL_ROOTS", (test,))
    monkeypatch.setattr(paths, "TEST_DATA_ROOTS", (data,))
    with pytest.raises(paths.UnsafeTargetError):
        paths.assert_safe_test_target(link, data)
    for bad in (str(test / "a:b"), str(test / "x."),
                str(test / 'q"q'), str(test / "%PATH%")):
        with pytest.raises(paths.UnsafeTargetError):
            paths.assert_safe_test_target(bad, data)
    ok_install, ok_data = paths.assert_safe_test_target(test / "app", data)
    assert ok_install.name == "app" and ok_data == data.resolve()


def test_rescue_judged_hash_and_cmd_paths(tmp_path, monkeypatch):
    installer = tmp_path / "setup.exe"
    installer.write_bytes(b"fake-installer")
    digest = hashlib.sha256(b"fake-installer").hexdigest()
    monkeypatch.setattr(
        rescue, "sha256_file",
        lambda p: hashlib.sha256(p.read_bytes()).hexdigest())
    out = tmp_path / "rescue"
    cmd = rescue.write_rescue(
        {"installer": str(installer), "sha256": digest},
        tmp_path / "install", tmp_path / "data", target_dir=out)
    assert cmd.is_file()
    record = json.loads((out / "known-good.json").read_text(encoding="utf-8"))
    assert record == {"installer": str(installer), "sha256": digest}
    for known, install in (
            ({"installer": str(installer), "sha256": "0" * 64}, tmp_path),
            ({"installer": str(installer), "sha256": ""}, tmp_path),
            ({"installer": ["x"], "sha256": digest}, tmp_path),
            ("garbage", tmp_path),
            ({"installer": str(installer), "sha256": digest},
             tmp_path / 'in"st\ncalc'),
            ({"installer": str(installer), "sha256": digest},
             tmp_path / "%PATH%")):
        target = tmp_path / "r-bad"
        with pytest.raises((ValueError, FileNotFoundError)):
            rescue.write_rescue(known, install, tmp_path, target_dir=target)
        assert not (target / "Rescue-Jarvis.cmd").exists()
    with pytest.raises((ValueError, FileNotFoundError)):
        rescue.launch(tmp_path / "evil.bat")
    with pytest.raises((ValueError, FileNotFoundError)):
        rescue.launch(["x"])


def test_preflight_garbage_never_crashes_or_echoes(tmp_path):
    installer = tmp_path / "setup.exe"
    installer.write_bytes(b"x")
    for args in ((tmp_path, ["x"], tmp_path, tmp_path),
                 (["x"], installer, tmp_path, tmp_path),
                 (tmp_path, installer, str(tmp_path), str(tmp_path)),
                 (tmp_path, tmp_path / SECRET, tmp_path, tmp_path)):
        problems = preflight.preflight(*args)
        assert isinstance(problems, list) and problems
        assert SECRET not in " ".join(problems)
        assert all(isinstance(p, str) and len(p) <= 1024 for p in problems)
