import asyncio, inspect, json
import pytest

def _registry(tmp_path, rows):
    from src.models.registry import ModelRegistry
    p = tmp_path / 'r.json'; pr = tmp_path / 'pr.json'; pr.write_text('{}')
    p.write_text(json.dumps({'models': rows}))
    return ModelRegistry(str(p), str(pr)), p

def _row(i, **kw):
    return {'model_id': i, 'version': 'v1', 'model_type': 'llm', 'name': 'M', **kw}

def test_model_reload_replaces_and_dedupes(tmp_path):
    r, p = _registry(tmp_path, [_row('a'), _row('b')])
    p.write_text(json.dumps({'models': [_row('a')]})); r.reload(); r.reload()
    assert list(r._models) == ['a']
    assert r._name_index == {'M': ['a']} and r._version_index == {'v1': ['a']}

def test_model_reload_bad_rows_skipped_garbage_cleaned(tmp_path):
    r, p = _registry(tmp_path, [_row('a')])
    p.write_text(json.dumps({'models': [_row('c', estimated_cost_per_1k='x', status={'secret': 'S'}, tags='abc', capabilities={'x': 1}, max_tokens=True, temperature=float('nan')), {'model_id': ['x']}, _row('d')]}))
    r.reload()
    assert list(r._models) == ['c', 'd']
    m = r._models['c']
    assert m.estimated_cost_per_1k == 0.01 and m.status == 'registered'
    assert m.tags == [] and m.capabilities == [] and m.max_tokens == 4096

def test_model_reload_corrupt_keeps_last_known(tmp_path):
    r, p = _registry(tmp_path, [_row('a')])
    p.write_text(json.dumps(['notdict'])); r.reload()
    assert list(r._models) == ['a']
    p.unlink(); r.reload(); assert list(r._models) == []

def test_plugin_reload_state_replaces_and_fake_success(tmp_path):
    from src.plugins.manager import PluginManager, reload_plugin
    assert inspect.iscoroutinefunction(reload_plugin)
    pm = PluginManager.__new__(PluginManager)
    pm.plugins_dir = tmp_path; pm._plugins = {}; pm._metadata = {}; pm._status = {}; pm._errors = {}
    pm._state_file = tmp_path / 'plugin_state.json'
    pm._state_file.write_text(json.dumps({'metadata': {'a': {'name': 'a', 'version': '1'}, 'b': {'name': 'b', 'version': '1'}}}))
    pm.reload_all_state(); assert set(pm._metadata) == {'a', 'b'}
    pm._state_file.write_text(json.dumps({'metadata': {'a': {'name': 'a', 'version': '2'}}}))
    pm.reload_all_state(); assert set(pm._metadata) == {'a'}
    pm._state_file.write_text('{bad'); pm.reload_all_state(); assert set(pm._metadata) == {'a'}
    pm._plugins = {'a': object()}
    async def fail(n): return False
    pm.stop_plugin = fail; pm.initialize_plugin = fail; pm.start_plugin = fail
    assert asyncio.run(pm.reload_plugin('a')) is False

def test_config_reload_copy_and_defaults_fallback(monkeypatch):
    from src.config_manager import ConfigManager
    cm = ConfigManager(); out = cm.reload()
    out['ai_provider_model'] = 'HACKED'
    assert cm.get('ai_provider_model') != 'HACKED'
    monkeypatch.setattr(ConfigManager, '_validate_configs', lambda self: (_ for _ in ()).throw(ValueError('secret=S')))
    out = cm.reload()
    assert out['ai_provider_model'] == 'gpt-4o-mini'
    monkeypatch.undo(); cm.reload()

def test_cache_and_authority_tamper():
    from src.common.singleton import ReloadableCache
    c = ReloadableCache(); assert c.get('k', lambda: 1) == 1
    c._generation = 'x'; c.reload(); assert c.get('k', lambda: 2) == 2
    with pytest.raises(TypeError): c.get('k2', 'notcallable')
    from src.security import authority_mode as am
    am._snapshot = {'secret': 'S'}
    assert am.current_mode() in ('standard', 'full')
    am.reload(); assert am.current_mode() in ('standard', 'full')
