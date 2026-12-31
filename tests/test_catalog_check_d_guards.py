from src.gateway.skill_library import catalog_dir, resolved_tier, scan_catalog

def test_catalog_dir_whitespace_env_falls_back(monkeypatch):
    monkeypatch.setenv("JARVIS_SKILL_CATALOG_DIR", "  ")
    assert catalog_dir().endswith("skill_catalog")

def test_resolved_tier_container_no_ride():
    out = resolved_tier({"source_tier": {"secret": "x"}, "source": ["y"]})
    assert isinstance(out, str) and "secret" not in out

def test_resolved_tier_non_dict_no_crash():
    assert isinstance(resolved_tier("garbage"), str)

def test_scan_error_no_exc_text(monkeypatch, tmp_path):
    pkg = tmp_path / "badpkg"; pkg.mkdir()
    monkeypatch.setenv("JARVIS_SKILL_CATALOG_DIR", str(tmp_path))
    import src.gateway.skill_packages as sp
    def boom(path): raise ValueError("SECRET-TOKEN-123")
    monkeypatch.setattr(sp, "inspect_path", boom)
    rows = scan_catalog()
    assert rows and "SECRET" not in rows[0]["error"]
