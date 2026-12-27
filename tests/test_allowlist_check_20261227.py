"""allowlist-check guards: shell-host lock + read/write shape bounds."""
import json

import pytest

from src.ai.host_command import allowlist as A

BASE = {"capability_id": "x", "program": "git", "subcommands": ["status"]}


def test_shell_and_interpreter_hosts_must_lock_template():
    for prog in ("powershell.exe", "pwsh.exe", "bash", "sh", "zsh",
                 "python", "python3.12", "python.exe", "node",
                 "wscript", "cscript", "mshta", "rundll32",
                 "regsvr32", "wsl", "perl", "ruby"):
        normalized, error = A.validate_allowlist_entry(
            dict(BASE, program=prog, subcommands=None, arg_patterns=None))
        assert normalized is None and error, prog
    # Locked template still allowed; ordinary program untouched.
    ok, error = A.validate_allowlist_entry(dict(
        BASE, program="python", subcommands=["-m"],
        arg_patterns=["pytest"]))
    assert error is None and ok["program"] == "python"
    ok, error = A.validate_allowlist_entry(BASE)
    assert error is None


def test_unknown_fields_never_echoed():
    for entry in (dict(BASE, **{"api_key=SECRETXYZ": "v"}),
                  {**BASE, ("k", "SECRETXYZ"): 1},
                  dict(BASE, **{"x" * 5000: 1})):
        normalized, error = A.validate_allowlist_entry(entry)
        assert normalized is None
        assert "SECRETXYZ" not in error and len(error) < 100


def test_corrupt_encoding_and_version_fail_closed(tmp_path, monkeypatch):
    path = tmp_path / "allowlist.json"
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(path))
    path.write_bytes(b"\xff\xfe{bad")
    assert A.load_allowlist() == ([], True)
    path.write_text(json.dumps({"version": "false", "entries": [BASE]}))
    assert A.load_allowlist() == ([], True)
    path.write_text(json.dumps({"version": 1, "entries": [BASE]}))
    entries, damaged = A.load_allowlist()
    assert not damaged and len(entries) == 1
    versions = tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME
    versions.mkdir()
    (versions / "20260101T000000000000.json").write_bytes(b"\xff\xfe")
    with pytest.raises(ValueError) as exc:
        A.rollback_allowlist(
            "20260101T000000000000.json", principal="owner")
    assert "codec" not in str(exc.value)


def test_save_backup_bounded_and_principal_normalized(tmp_path, monkeypatch):
    path = tmp_path / "allowlist.json"
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(path))
    path.write_text("x" * (A.ALLOWLIST_MAX_FILE_BYTES + 1))
    saved = A.save_allowlist([BASE], principal="  owner  ")
    assert saved["backup_version"] is None
    versions = tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME
    assert not versions.exists() or not list(versions.glob("*.json"))
    assert json.loads(path.read_text())["updated_by"] == "owner"


def test_list_versions_skips_garbage_names(tmp_path, monkeypatch):
    path = tmp_path / "allowlist.json"
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(path))
    versions = tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME
    versions.mkdir()
    (versions / ("SECRETXYZ" + "y" * 200 + ".json")).write_text("{}")
    (versions / "20260101T000000000000.json").write_text(
        json.dumps({"entries": [BASE]}))
    listed = A.list_versions()
    assert [v["version"] for v in listed] == [
        "20260101T000000000000.json"]
    assert listed[0]["count"] == 1
