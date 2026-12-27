"""uninstall-check guards: uninstall shapes fail-closed.

Probe-proven defects (2026-12-26): skill_install.uninstall followed a
symlink alias and deleted the sibling victim dir (leaving a dangling
alias, returning True); nested skill_id deleted a subdir of another
skill. external_plugins uninstall crashed on garbage registry rows,
crashed AFTER saving the registry when install_dir was container/
missing (half-uninstall), fake-succeeded for file/root install_dir,
and str()-ed container space_id into a repr identity.
skill_packages.uninstall_package crashed/repr-leaked on container
skill_id. selfupgrade uninstall str()-ed container install_dir into
a path and echoed its repr (token) in UnsafeTargetError.
"""
import json
import os

import pytest
from fastapi import HTTPException

from src.gateway import external_plugins as ep
from src.gateway import skill_install as si
from src.gateway import skill_packages as sp


def test_skill_uninstall_never_follows_symlink_or_nested(tmp_path, monkeypatch):
    root = tmp_path / "pkgs"
    (root / "victim" / "sub").mkdir(parents=True)
    (root / "victim" / "f.txt").write_text("x")
    os.symlink(root / "victim", root / "alias")
    monkeypatch.setattr(si, "packages_dir", lambda: str(root))
    assert si.uninstall("alias") is False
    assert (root / "victim" / "f.txt").exists()
    assert si.installed_dir("alias") is None
    assert si.uninstall("victim/sub") is False
    assert (root / "victim" / "sub").exists()
    assert si.uninstall("victim") is True
    assert not (root / "victim").exists()


class _Ctx:
    principal = "h"
    is_root = True


def _plugin_env(tmp_path, monkeypatch, plugins):
    root = tmp_path / "external-plugins"
    root.mkdir(exist_ok=True)
    (root / "p1").mkdir(exist_ok=True)
    (root / "p1" / "f").write_text("x")
    (root / "registry.json").write_text(json.dumps({"plugins": plugins}))
    monkeypatch.setattr(ep, "_plugins_root", lambda: root)
    monkeypatch.setattr(ep, "_guard_record", lambda ctx, rec, mutate: None)
    monkeypatch.setattr(ep, "_audit_emit", lambda *a, **k: None)
    return root


def test_plugin_uninstall_garbage_rows_do_not_crash(tmp_path, monkeypatch):
    root = _plugin_env(tmp_path, monkeypatch, [
        "junk", {"space_id": ""},
        {"id": "p1", "space_id": "", "install_dir": str(tmp_path / "external-plugins" / "p1")},
    ])
    out = ep.uninstall_external_plugin("p1", space_id=None, principal="h", context=_Ctx())
    assert out == {"uninstalled": "p1", "space_id": ""}
    assert not (root / "p1").exists()


@pytest.mark.parametrize("install_dir", ["CONTAINER", "MISSING", "FILE", "ROOT", "OUTSIDE"])
def test_plugin_uninstall_bad_install_dir_refuses_before_mutating(
        tmp_path, monkeypatch, install_dir):
    root = tmp_path / "external-plugins"
    value = {
        "CONTAINER": ["x", "token=SECRET"],
        "FILE": str(root / "afile"),
        "ROOT": str(root),
        "OUTSIDE": str(tmp_path / "elsewhere"),
    }.get(install_dir)
    record = {"id": "p1", "space_id": ""}
    if install_dir != "MISSING":
        record["install_dir"] = value
    root = _plugin_env(tmp_path, monkeypatch, [record])
    (root / "afile").write_text("x")
    (tmp_path / "elsewhere").mkdir(exist_ok=True)
    before = (root / "registry.json").read_text()
    with pytest.raises(HTTPException) as ei:
        ep.uninstall_external_plugin("p1", space_id=None, principal="h", context=_Ctx())
    assert ei.value.status_code == 409
    assert "SECRET" not in str(ei.value.detail)
    assert (root / "registry.json").read_text() == before
    assert (root / "afile").exists() and (tmp_path / "elsewhere").exists()


def test_plugin_uninstall_container_space_not_repr_identity(tmp_path, monkeypatch):
    _plugin_env(tmp_path, monkeypatch, [
        {"id": "p1", "space_id": ["s"],
         "install_dir": str(tmp_path / "external-plugins" / "p1")}])
    with pytest.raises(HTTPException) as ei:
        ep.uninstall_external_plugin("p1", space_id=None, principal="h", context=_Ctx())
    assert ei.value.status_code in (404, 409)
    assert "['s']" not in str(ei.value.detail)


def test_skill_package_uninstall_container_id_bounded():
    with pytest.raises(sp.SkillPackageError) as ei:
        sp.uninstall_package(["token=SECRET"])  # type: ignore[arg-type]
    assert "SECRET" not in str(ei.value)
    with pytest.raises(sp.SkillPackageError):
        sp.uninstall_package("ok-id", principal=["x"])  # type: ignore[arg-type]


def test_selfupgrade_uninstall_garbage_path_bounded():
    from src.selfupgrade import install as su
    from src.selfupgrade.paths import UnsafeTargetError
    for bad in (["x"], None, 123, {"token": "SECRET"}):
        with pytest.raises(UnsafeTargetError) as ei:
            su.uninstall(bad)  # type: ignore[arg-type]
        assert "SECRET" not in str(ei.value)
