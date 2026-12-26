from src.gateway import skill_install as si
def test_installed_dir_rejects_escape(monkeypatch, tmp_path):
    monkeypatch.setattr(si, "packages_dir", lambda: str(tmp_path))
    assert si.installed_dir("../outside") is None
    assert si.installed_dir("/etc") is None
def test_commit_rejects_escape(monkeypatch, tmp_path):
    monkeypatch.setattr(si, "packages_dir", lambda: str(tmp_path))
    staged = si.StagedPackage.__new__(si.StagedPackage)
    staged._staging_root = str(tmp_path / "stage"); staged._backup = ""
    import pytest
    with pytest.raises(si.SkillInstallError):
        staged.commit("../evil")
