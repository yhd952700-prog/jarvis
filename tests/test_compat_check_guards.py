"""compat-check guards: residual compatibility shapes fail closed.

Probe evidence (2026-12-27): startup gate failed open on a garbage
app_version, assess_rollback coerced bool/float/str target_schema and
echoed container target_version repr, CompatFinding split a bare-string
files value per character and rode sensitive data into to_dict,
env_compat crashed on garbage names/mappings and let ``../`` escape
the legacy home dir, compat matrix render let ``|``/newlines forge
extra table rows.
"""
from __future__ import annotations

import pytest

from src.common import env_compat as E
from src.upgrade import compat as C
from src.upgrade import compat_matrix as M


def _bound_data_dir(tmp_path):
    key = tmp_path / "data" / "model_config.key"
    key.parent.mkdir(parents=True)
    key.write_bytes(b"JARVIS-RAW-1:AAAA")
    return tmp_path


def test_startup_gate_garbage_version_fails_closed(tmp_path):
    d = _bound_data_dir(tmp_path)
    assert C.required_min_build_all(d) is not None
    for bad in ({"k": "secret"}, "not-a-version!!", "", None, True, 1.5):
        msg = C.check_startup_compat(d, bad)
        assert msg is not None and "secret" not in msg
    assert C.check_startup_compat(d, "999.0.0") is None
    assert C.check_startup_compat(d, "0.0.1") is not None
    assert C.check_startup_compat({"k": 1}, "1.0.0") is not None


def test_assess_rollback_judges_entry_shapes(tmp_path):
    for bad_schema in (True, 1.9, "2", float("nan"), {"s": 1}, -1):
        with pytest.raises(ValueError) as ei:
            C.assess_rollback(tmp_path, target_schema=bad_schema)
        assert "secret" not in str(ei.value)
    with pytest.raises(ValueError):
        C.assess_rollback(tmp_path, target_version={"k": "secret"})
    with pytest.raises(ValueError):
        C.assess_rollback({"k": 1})
    with pytest.raises(ValueError):
        C.assess_rollback(tmp_path, backup_dir={"k": 1})
    report = C.assess_rollback(tmp_path, target_version="0.1.1", target_schema=1)
    assert report.target_schema == 1


def test_finding_and_report_direct_construction_judged():
    f = C.CompatFinding("c", "t", "refuse", "d", files="one.txt",
                        data={"token": "x", "rows": 3})
    assert f.level is C.CompatLevel.REFUSE
    assert f.to_dict()["files"] == ["one.txt"]
    assert f.to_dict()["data"] == {"rows": 3}
    with pytest.raises(ValueError):
        C.CompatFinding({"k": "secret"}, "t", C.CompatLevel.DIRECT, "d")
    with pytest.raises(ValueError):
        C.CompatFinding("c", "t", "bogus", "d")
    with pytest.raises(ValueError):
        C.CompatReport("1", {"s": 1}, [])
    with pytest.raises(ValueError):
        C.CompatReport("1", 1, "abc")
    with pytest.raises(C.DataCompatError):
        C.apply_rollback_downgrades("abc", ".")


def test_env_compat_garbage_shapes():
    assert E.get_env({"k": 1}) is None
    assert E.get_env("JARVIS_NOPE_XYZ", {"k": "secret"}) is None
    assert E.get_env("JARVIS_NOPE_XYZ", "fallback") == "fallback"
    assert E.resolve_config_key(["jarvis.x"], "jarvis.x", "d") == "d"
    assert E.resolve_config_key({}, {"k": 1}, "d") == "d"
    assert E.resolve_config_key({"liuhao.x": 1}, "jarvis.x") == 1
    with pytest.raises(ValueError):
        E.new_or_legacy_dir({"k": 1}, "/tmp")
    assert E.new_or_legacy_dir("/tmp", "/nonexistent-xyz").as_posix() == "/tmp"
    with pytest.raises(ValueError):
        E.app_data_dir({"k": 1})
    with pytest.raises(ValueError):
        E.legacy_home_subdir("../escape")
    with pytest.raises(ValueError):
        E.legacy_home_subdir("a/b")
    assert E.legacy_home_subdir("state").name == "state"


def test_compat_matrix_rows_and_render_judged():
    row = M.CompatRow("plugin", "a|b\n|fake|row|", "partial", "1", "n", "e")
    assert row.surface is M.CompatSurface.PLUGIN
    assert row.status is M.CompatStatus.PARTIAL
    out = M.render_markdown((row,) + M.MATRIX[1:])
    assert len(out.strip().splitlines()) == 10
    assert "|fake|row|" not in out
    with pytest.raises(ValueError):
        M.CompatRow(M.CompatSurface.PLUGIN, "c", M.CompatStatus.PARTIAL,
                    "1", {"k": "secret"}, "e")
    with pytest.raises(ValueError):
        M.validate_matrix("abc")
    with pytest.raises(ValueError):
        M.validate_matrix(({"surface": "plugin"},) + M.MATRIX[1:])
    M.validate_matrix()


def test_legacy_name_helpers_judged():
    assert E.legacy_env_name("JARVIS_FOO") == "LIUHAO_FOO"
    assert E.new_env_name("LIUHAO_FOO") == "JARVIS_FOO"
    with pytest.raises(ValueError):
        E.legacy_env_name({"k": 1})
    with pytest.raises(ValueError):
        E.legacy_config_key(None)
