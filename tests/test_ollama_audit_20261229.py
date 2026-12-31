from src.common.localmodel_value import (
    judged_local_model_load, local_model_may_load)


def test_owner_picked_fits_bounded_loads():
    assert judged_local_model_load(True, True, 4000, 8000, 300) == "load_bounded"
    assert local_model_may_load(True, True, 4000, 8000, 0) is True
    assert judged_local_model_load(True, True, 8000, 8000, 3600) == "load_bounded"


def test_no_owner_pick_never_preselected():
    # Ollama run/pull picks by name; Jarvis has no default model, a
    # probed/first model must never auto-load without owner pick.
    assert judged_local_model_load(False, True, 4000, 8000, 300) == "refuse_no_owner_pick"
    assert local_model_may_load(False, True, 4000, 8000, 300) is False


def test_weights_licence_and_size_refused():
    # Runtime MIT does not cover weights; unchecked weights never load.
    assert judged_local_model_load(True, False, 4000, 8000, 300) == "refuse_weights_licence_unchecked"
    assert judged_local_model_load(True, True, 9000, 8000, 300) == "refuse_too_large"


def test_unbounded_residency_and_garbage_refused():
    # keep_alive -1 (forever) / over an hour: memory held hostage.
    assert judged_local_model_load(True, True, 4000, 8000, -1) == "refuse_unbounded_residency"
    assert judged_local_model_load(True, True, 4000, 8000, 3601) == "refuse_unbounded_residency"
    for args in [("yes", True, 4000, 8000, 300), (True, 1, 4000, 8000, 300),
                 (True, True, True, 8000, 300), (True, True, 0, 8000, 300),
                 (True, True, 4000, "8000", 300), (True, True, 4000, 8000, "300"),
                 (True, True, 4000, 8000, -2), (None, True, 4000, 8000, 300)]:
        assert judged_local_model_load(*args) is None
        assert local_model_may_load(*args) is False
