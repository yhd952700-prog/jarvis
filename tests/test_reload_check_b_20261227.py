import json
import os


def _row(**kw):
    return {"model_id": "m", "version": "1", "model_type": "llm",
            "name": "n", **kw}


def test_huge_int_and_future_shapes_neutral():
    from src.common.reload_value import clean_model_row
    huge = 10 ** 400
    for key in ("estimated_cost_per_1k", "temperature", "created_at"):
        out = clean_model_row(_row(**{key: huge}))
        assert out is not None
    out = clean_model_row(_row(eval_metrics={"a": huge, "b": 1.5}))
    assert out["eval_metrics"] == {"b": 1.5}
    out = clean_model_row(_row(created_at=1e308,
                               estimated_cost_per_1k=1e308))
    assert out["created_at"] < 4102444800
    assert out["estimated_cost_per_1k"] <= 1_000_000


def test_cache_evil_and_mutable_keys_never_hit():
    from src.common.singleton import ReloadableCache
    c = ReloadableCache()
    assert c.get("real", lambda: "VALUE") == "VALUE"

    class Evil:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    class Boom:
        def __eq__(self, other):
            raise RuntimeError("boom")

    assert c.get(Evil(), lambda: "OTHER") == "OTHER"
    assert c.get(Boom(), lambda: "X") == "X"
    key = ["a"]
    c2 = ReloadableCache()
    assert c2.get(key, lambda: "V1") == "V1"
    key.append("b")
    assert c2.get(key, lambda: "V2") == "V2"
    # judged exact keys still cache
    calls = []
    c3 = ReloadableCache()
    assert c3.get(("a", 1), lambda: calls.append(1) or "T") == "T"
    assert c3.get(("a", 1), lambda: calls.append(2) or "U") == "T"
    assert calls == [1]


def test_authority_evil_mode_and_env_not_echoed(monkeypatch):
    from src.security import authority_mode as am

    class EvilStr(str):
        def strip(self):
            return "full"

        def lower(self):
            return "full"

    assert am.parse_mode(EvilStr("standard")) == "standard"
    assert am.parse_mode(" full ") == "full"
    monkeypatch.setenv(am.ENV_VAR, "sk-" + "a" * 40)
    assert "sk-" not in am.describe()["env_value"]
    monkeypatch.setenv(am.ENV_VAR, "full")
    assert am.describe()["env_value"] == "full"


def test_plugin_state_strict_bounded_no_symlink(tmp_path):
    from src.plugins.manager import PluginManager
    pm = PluginManager.__new__(PluginManager)
    pm.plugins_dir = tmp_path
    pm._plugins = {}
    pm._metadata = {}
    pm._status = {}
    pm._errors = {}
    pm._state_file = tmp_path / "plugin_state.json"
    pm._state_file.write_text(
        '{"metadata":{"a":{"name":"good","version":"1"},'
        '"a":{"name":"evil","version":"2"}}}')
    pm.reload_all_state()
    assert pm._metadata == {}
    pm._state_file.write_text(json.dumps(
        {"metadata": {"a": {"name": "a", "version": "1"}}}))
    pm.reload_all_state()
    assert set(pm._metadata) == {"a"}
    target = tmp_path / "else.json"
    target.write_text(json.dumps(
        {"metadata": {"b": {"name": "b", "version": "1"}}}))
    pm._state_file.unlink()
    os.symlink(target, pm._state_file)
    pm.reload_all_state()
    assert set(pm._metadata) == {"a"}


def test_config_reload_refuses_symlinked_files(tmp_path, monkeypatch):
    from src import config_manager as cm_mod
    cfg = tmp_path / "configs"
    cfg.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"ai_provider_model": "LINKED"}))
    os.symlink(outside, cfg / "evil.json")
    (cfg / "good.json").write_text(
        json.dumps({"ai_provider_model": "GOOD"}))
    env_target = tmp_path / "env-target"
    env_target.write_text("AI_PROVIDER_MODEL=ENVLINKED\n")
    env_link = tmp_path / ".env"
    os.symlink(env_target, env_link)
    monkeypatch.setattr(cm_mod, "CONFIG_DIR", cfg)
    monkeypatch.setattr(cm_mod, "ENV_FILE", env_link)
    cm = cm_mod.ConfigManager()
    out = cm.reload()
    assert out.get("ai_provider_model") != "LINKED"
    assert "ENVLINKED" not in json.dumps(out)
    monkeypatch.undo()
    cm.reload()
