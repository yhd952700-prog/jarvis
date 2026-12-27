"""install-check guards: skill install shape judgement fail-closed.

Probe-proven defects (2026-12-26): container skill_id was str()-ed
into a literal "['x']" directory name and commit attempted the
rename; container rel paths rode _guarded the same way; garbage
hashes hashed their repr; container origin/format/main/hint rode
StagedPackage into manifest_name repr; stage_path/stage_directory
container paths crashed TypeError; read_installed_files echoed
container repr in its error.
"""
import os

import pytest

from src.gateway import skill_install as si


def _staged(tmp_path, **kw):
    root = tmp_path / "stage"
    root.mkdir(exist_ok=True)
    (root / "SKILL.md").write_text("hi", encoding="utf-8")
    args = dict(origin="x.zip", fmt="agent-skill", main_file="SKILL.md")
    args.update(kw)
    return si.StagedPackage(str(root), **args)


def test_container_skill_id_never_becomes_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(si, "packages_dir", lambda: str(tmp_path / "pkgs"))
    staged = _staged(tmp_path)
    with pytest.raises(si.SkillInstallError):
        staged.commit(["x"])
    assert si.installed_dir(["x"]) is None
    assert si.uninstall(["x"]) is False
    assert not (tmp_path / "pkgs" / "['x']").exists()
    with pytest.raises(si.SkillInstallError) as exc:
        si.read_installed_files({"token": "SECRET"})
    assert "SECRET" not in str(exc.value)


def test_overwrite_false_string_never_overwrites(monkeypatch, tmp_path):
    pkgs = tmp_path / "pkgs"
    (pkgs / "demo").mkdir(parents=True)
    (pkgs / "demo" / "old.txt").write_text("old", encoding="utf-8")
    monkeypatch.setattr(si, "packages_dir", lambda: str(pkgs))
    staged = _staged(tmp_path)
    with pytest.raises(si.SkillInstallError):
        staged.commit("demo", overwrite="false")
    assert (pkgs / "demo" / "old.txt").exists()


def test_garbage_hashes_refused_not_repr_hashed():
    with pytest.raises(si.SkillInstallError):
        si.compute_package_hash([("a", "b")])
    with pytest.raises(si.SkillInstallError):
        si.compute_package_hash({"a": 123})
    with pytest.raises(si.SkillInstallError):
        si.compute_package_hash({("a",): "b" * 64})
    good = si.compute_package_hash({"a": "b" * 64})
    assert len(good) == 64


def test_staged_package_garbage_fields_refused(tmp_path):
    with pytest.raises(si.SkillInstallError):
        _staged(tmp_path, origin={"token": "SECRET"})
    with pytest.raises(si.SkillInstallError):
        _staged(tmp_path, main_file=["SKILL.md"])
    with pytest.raises(si.SkillInstallError):
        _staged(tmp_path, hint={"x": 1})


def test_finalize_entrypoints_shape(tmp_path, monkeypatch):
    staged = _staged(tmp_path)
    monkeypatch.setattr(si, "_hash_files", lambda r, f: {"SKILL.md": "a" * 64})
    with pytest.raises(si.SkillInstallError):
        staged.finalize("abc")
    with pytest.raises(si.SkillInstallError):
        staged.finalize(["abc"])
    with pytest.raises(si.SkillInstallError):
        staged.finalize([{"script": ["SKILL.md"]}])
    entry = {"script": "SKILL.md"}
    staged.finalize([entry])
    assert entry["script_sha256"] == "a" * 64


def test_stage_paths_and_upload_shape():
    with pytest.raises(si.SkillInstallError):
        si.stage_path(["/tmp"])
    with pytest.raises(si.SkillInstallError):
        si.stage_directory(123)
    with pytest.raises(si.SkillInstallError):
        si.stage_upload("a.md", "hello")
    with pytest.raises(si.SkillInstallError):
        si.stage_upload(["a.md"], b"hi")
    assert si._guarded("/tmp", ["a"]) is None
    assert os.path.basename(si._guarded("/tmp", "a")) == "a"
