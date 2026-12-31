"""Settings residual guards e (settings-check-e 20261227).

Small JSON settings files (authority / privacy / workspace-name /
wake / host-command-confirm) read unbounded with duplicate keys
last-wins: a duplicated key flipped standard->full authority,
research off->on, listening off->on and confirmation on->off,
unknown secret keys rode every rewrite, a container workspace
name rode its repr as the brand, and the wake save followed a
symlink over its target. Probes ran only in temp dirs.
"""
import json
import os


def test_authority_duplicate_and_oversized_never_full(tmp_path, monkeypatch):
    from src.security import authority_mode as am

    target = tmp_path / "authority.json"
    monkeypatch.setenv(am.SETTINGS_FILE_ENV, str(target))
    monkeypatch.delenv(am.ENV_VAR, raising=False)
    target.write_text('{"mode":"standard","mode":"full"}')
    assert am.stored_mode() == "standard"
    target.write_text('{"mode":"full","pad":"' + "x" * 2_000_000 + '"}')
    assert am.stored_mode() == "standard"
    target.write_text('{"mode":"full","api_key":"SECRET1"}')
    assert am.stored_mode() == "full"
    am.set_stored_mode("standard", updated_by="alice")
    assert "SECRET1" not in target.read_text()


def test_privacy_duplicate_secret_rewrite_and_oversized(tmp_path, monkeypatch):
    import src.ai.web_research as wr

    target = tmp_path / "privacy.json"
    monkeypatch.setenv(wr.SETTINGS_FILE_ENV, str(target))
    monkeypatch.delenv(wr.ENABLE_ENV, raising=False)
    target.write_text(
        '{"web_research_enabled":false,"web_research_enabled":true,'
        '"api_key":"SECRET2"}')
    # Duplicate keys rejected: explicit stored choice is not
    # shadowed; garbage document reads default-on only via the
    # documented default, never via the duplicated true.
    assert wr._read_settings() == {}
    wr.set_research_enabled(False)
    text = target.read_text()
    assert "SECRET2" not in text and "api_key" not in text
    assert wr.stored_research_enabled() is False
    target.write_text(
        '{"web_research_enabled":false,"pad":"' + "x" * 2_000_000 + '"}')
    assert wr._read_settings() == {}


def test_workspace_name_container_oversized_secret(tmp_path, monkeypatch):
    from src import brand

    target = tmp_path / "workspace.json"
    monkeypatch.setenv(brand.WORKSPACE_SETTINGS_ENV, str(target))
    target.write_text(json.dumps(
        {"name_zh": ["SECRET3"], "api_key": "SECRET3"}))
    assert brand.load_workspace_settings() == {}
    assert brand.resolve_brand()["name_zh"] == brand.BRAND_NAME_ZH
    target.write_text(json.dumps(
        {"name_zh": "名" * 100_000, "api_key": "SECRET3"}))
    assert brand.load_workspace_settings() == {}
    target.write_text(
        '{"name_zh":"阿强","name_zh":"坏名","api_key":"SECRET3"}')
    assert brand.load_workspace_settings() == {}
    target.write_text(json.dumps(
        {"name_zh": "旧名", "api_key": "SECRET3", "junk": "y" * 5000}))
    brand.set_workspace_name("新名")
    text = target.read_text()
    assert "SECRET3" not in text and "junk" not in text
    assert brand.resolve_brand()["name_zh"] == "新名"


def test_wake_duplicate_oversized_secret_and_symlink(tmp_path, monkeypatch):
    from src.voice import wake

    monkeypatch.setattr(wake, "wake_model_dir", lambda: tmp_path)
    target = tmp_path / "wake.json"
    target.write_text(
        '{"listening_enabled":false,"listening_enabled":true,'
        '"api_key":"SECRET4"}')
    assert wake.get_listening_enabled() is False
    assert wake._load_wake_settings() == {}
    target.write_text(
        '{"listening_enabled":true,"pad":"' + "x" * 2_000_000 + '"}')
    assert wake.get_listening_enabled() is False
    target.write_text(json.dumps(
        {"listening_enabled": True, "api_key": "SECRET4"}))
    wake._save_wake_settings(
        {**wake._load_wake_settings(), "listening_enabled": False})
    assert "SECRET4" not in target.read_text()
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL")
    target.unlink()
    os.symlink(victim, target)
    wake._save_wake_settings({"listening_enabled": False})
    assert victim.read_text() == "ORIGINAL"


def test_confirm_duplicate_never_disables(tmp_path, monkeypatch):
    from src.ai.host_command import confirm

    target = tmp_path / "confirm.json"
    monkeypatch.setenv(confirm.SETTINGS_FILE_ENV, str(target))
    monkeypatch.delenv(confirm.ENV_VAR, raising=False)
    target.write_text(
        '{"confirmation_enabled":true,"confirmation_enabled":false}')
    confirm.reload()
    assert confirm.stored_enabled() is True
    target.write_text('{"confirmation_enabled":false}')
    assert confirm.stored_enabled() is False
