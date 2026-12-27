"""manifest-check-c guards: skill permission manifest shape judgement.

TS core verdict is faked at the adapter seam (facts in, verdict out);
real-core parity stays with tests/gateway/test_skill_manifest.py.
"""
import pytest

from src.gateway import skill_manifest as sm


@pytest.fixture(autouse=True)
def fake_core(monkeypatch):
    def call(method, params):
        if method == "normalize":
            for row in params["files"]:
                for fact in row["paths"]:
                    if fact["absolute"] or fact["dotdot"]:
                        return {"error": {"code": "file_path", "index": 0}}
            for index, row in enumerate(params["network"]):
                if row["host_scheme"] or row["host_slash"] \
                        or row["host_at"] or row["host_space"]:
                    return {"error": {"code": "network_host",
                                      "index": index}}
            return {"permissions": params["actions"],
                    "requires_approval": []}
        if method == "approval":
            return {"problem": bool(params["requires_count"])
                    and not params["confirmed"]}
        if method == "declared":
            return {"ordered": [f["identity"] for f in params["rows"]]}
        raise AssertionError(method)

    monkeypatch.setattr(sm, "_call", call)


def test_windows_paths_and_blank_fields_refused():
    for paths in [[r"..\secret"], [r"a\..\..\secret"],
                  [r"C:\Windows\win.ini"], [r"\\host\share\x"],
                  ["  "], [""]]:
        with pytest.raises(sm.SkillManifestError):
            sm.normalize_permission_manifest(
                {"files": [{"access": "read", "paths": paths}]})
    with pytest.raises(sm.SkillManifestError):
        sm.normalize_permission_manifest(
            {"accounts": [{"provider": "  "}]})
    ok = sm.normalize_permission_manifest(
        {"files": [{"access": "read", "paths": ["workspace/**"]}],
         "accounts": [{"provider": "github"}]})
    assert ok["files"][0]["paths"] == ["workspace/**"]
    assert ok["accounts"][0]["provider"] == "github"


def test_host_must_be_hostname():
    for host in ["api.github.com:443", "api_github.com", "  ",
                 "-bad.example.com", "bad..example.com"]:
        with pytest.raises(sm.SkillManifestError):
            sm.normalize_permission_manifest(
                {"network": [{"host": host}]})
    ok = sm.normalize_permission_manifest(
        {"network": [{"host": "API.GitHub.com"}]})
    assert ok["network"][0]["host"] == "api.github.com"


def test_container_garbage_never_rides_error():
    with pytest.raises(sm.SkillManifestError) as exc:
        sm.normalize_permission_manifest([{"token": "sekrit"}])
    assert "sekrit" not in str(exc.value)
    with pytest.raises(sm.SkillManifestError) as exc:
        sm.normalize_permission_manifest(
            {"actions": [{"token": "sekrit"}]})
    assert "sekrit" not in str(exc.value)


def test_declared_bare_string_and_containers():
    manifest = sm.manifest_from_declared("filesystem.read")
    assert manifest["permissions"] == ["filesystem.read"]
    manifest = sm.manifest_from_declared(
        [{"token": "sekrit"}, "  ", "legacy.thing"])
    assert manifest["permissions"] == ["legacy.thing"]
    assert "sekrit" not in str(manifest)
    assert sm.manifest_from_declared(None)["permissions"] == []


def test_approval_gate_fail_closed_shapes():
    high = {"requires_approval": ["computer_terminal.run_script"]}
    assert sm.approval_problems(high, confirmed="false")
    assert sm.approval_problems(high, confirmed=1)
    assert sm.approval_problems(high, confirmed=True) == []
    assert sm.approval_problems(["x"], confirmed=True)
    assert sm.approval_problems(None, confirmed=True)
    bare = {"requires_approval": "computer_terminal.run_script"}
    problems = sm.approval_problems(bare, confirmed=False)
    assert problems and "computer_terminal.run_script" in problems[0]
    assert sm.approval_problems(
        {"requires_approval": [{"token": "sekrit"}]},
        confirmed=False)
    assert sm.approval_problems(
        {"requires_approval": []}, confirmed=False) == []
