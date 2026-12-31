from src.common.render_value import judged_scene_asset, scene_asset_may_load

BASE = dict(engine="three", asset_type="container", source="registry",
            preload=True, size_bytes=1024, unload_plan=True)

def test_registry_asset_preloads():
    assert judged_scene_asset(**BASE) == "load_preload"
    assert scene_asset_may_load(**BASE)

def test_large_asset_lazy_not_preload():
    kw = dict(BASE, size_bytes=32 * 1024 * 1024)
    assert judged_scene_asset(**kw) == "refuse_preload_too_large"
    assert judged_scene_asset(**dict(kw, preload=False)) == "load_lazy"

def test_remote_and_script_refused():
    assert judged_scene_asset(**dict(BASE, source="remote_url")) == "refuse_unregistered_source"
    assert judged_scene_asset(**dict(BASE, asset_type="script")) == "refuse_executable_asset"

def test_second_engine_and_no_unload_refused():
    assert judged_scene_asset(**dict(BASE, engine="playcanvas")) == "refuse_second_engine"
    assert judged_scene_asset(**dict(BASE, unload_plan=False)) == "refuse_no_unload_plan"

def test_garbage_none():
    assert judged_scene_asset(engine=[], asset_type={}, source=None,
                              preload="yes", size_bytes="big", unload_plan=1) is None
    assert not scene_asset_may_load(**dict(BASE, size_bytes=True))
    assert judged_scene_asset(**dict(BASE, size_bytes=0)) is None
