from src.common.render_value import judged_3d_backend, scene_may_start

BASE = dict(engine="three", requested="webgpu", webgpu_supported=True,
            init_awaited=True, scene_created=False, dispose_plan=True)

def test_webgpu_when_supported_and_awaited():
    assert judged_3d_backend(**BASE) == "webgpu"
    assert scene_may_start(**BASE)

def test_fallback_named_not_silent():
    kw = dict(BASE, webgpu_supported=False)
    assert judged_3d_backend(**kw) == "webgl2_fallback"

def test_no_swap_after_scene():
    kw = dict(BASE, scene_created=True, requested="webgl2")
    assert judged_3d_backend(**kw) is None

def test_second_engine_refused_and_dispose_required():
    assert judged_3d_backend(**dict(BASE, engine="babylon")) is None
    assert judged_3d_backend(**dict(BASE, dispose_plan=False)) is None
    assert judged_3d_backend(**dict(BASE, init_awaited=False)) == "webgl2_fallback"

def test_garbage_none():
    assert judged_3d_backend(engine=[], requested={}, webgpu_supported="yes",
                             init_awaited=1, scene_created="no", dispose_plan="yes") is None
    assert not scene_may_start(**dict(BASE, engine=None))
