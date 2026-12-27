"""host-check-c guards: danger quoted/path bypass + allowlist version read face."""
import json

from src.ai.host_command import allowlist as A
from src.ai.host_command.danger import classify


def test_quoted_and_path_prefixed_escalation_not_bypassed():
    for cmd in (
        '"runas" /user:admin cmd',
        r"C:\Windows\System32\runas.exe /user:admin cmd",
        r".\runas /user:admin cmd",
        "(runas /user:admin cmd)",
        "Start-Process cmd -Verb:RunAs",
        "Start-Process cmd -Verb 'RunAs'",
        r"C:\Windows\System32\schtasks.exe /create /tn x",
        '"schtasks" /create /tn x',
        r"C:\Windows\System32\sc.exe create svc",
        r"C:\Windows\System32\reg.exe add HKLM\Software\X",
        '"reg" add HKLM\\Software\\X',
    ):
        assert classify(cmd).is_escalation, cmd


def test_quoted_path_and_long_flag_danger_not_bypassed():
    for cmd in (
        '"del" /s C:\\data',
        r"C:\Windows\System32\format.com D:",
        '"shutdown" /s',
        "rm --recursive --force /data",
        "rm --force --recursive /data",
        "rm -r -f /data",
        "rm -f -r /data",
        "Remove-Item C:\\data -r -fo",
        "Remove-Item C:\\data -Recurse:$true",
    ):
        assert classify(cmd).is_dangerous, cmd
    assert classify("git status").dangerous is None
    assert classify("rm file.txt").dangerous is None
    assert classify("del file.txt").dangerous is None


def test_list_versions_metadata_bounded(tmp_path, monkeypatch):
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(tmp_path / "a.json"))
    vd = tmp_path / A.ALLOWLIST_VERSIONS_DIRNAME
    vd.mkdir()
    (vd / "20270101T000000000000.json").write_text(json.dumps({
        "entries": [1] * 99999,
        "updated_at": "x" * 100000,
        "updated_by": "secret\n" * 10000,
    }), encoding="utf-8")
    for i in range(60):
        (vd / f"20260102T000000{i:06d}.json").write_text(
            '{"entries": []}', encoding="utf-8")
    versions = A.list_versions()
    assert len(versions) <= 50
    planted = [v for v in versions if v["count"] != 0]
    assert planted and planted[0]["count"] == -1
    assert planted[0]["updated_at"] is None
    assert planted[0]["updated_by"] is None


def test_rollback_error_neutral_and_load_size_bounded(tmp_path, monkeypatch):
    monkeypatch.setenv(A.ALLOWLIST_FILE_ENV, str(tmp_path / "a.json"))
    try:
        A.rollback_allowlist("secret" * 10000 + ".json", principal="owner")
        raise AssertionError("should raise")
    except FileNotFoundError as exc:
        assert "secret" not in str(exc)
        assert len(str(exc)) < 100
    (tmp_path / "a.json").write_text(
        json.dumps({"entries": [], "pad": "x" * 2_000_000}), encoding="utf-8")
    assert A.load_allowlist() == ([], True)
