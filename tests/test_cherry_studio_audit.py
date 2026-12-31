"""Cherry Studio audit guard: multi-model compare judgement."""
from src.common.model_value import (
    judged_model_compare,
    judged_model_compare_results,
    model_compare_may_run,
)


def _entry(model="m-a", provider="p-a", cap=1.0, selected=True):
    return {"model": model, "provider": provider,
            "spend_cap": cap, "owner_selected": selected}


def _pair():
    return [_entry(), _entry("m-b", "p-b", 2.0)]


def test_owner_selected_bounded_pair_may_run():
    assert judged_model_compare(_pair()) == "allow_compare"
    assert model_compare_may_run(_pair()) is True
    four = [_entry(f"m-{i}", f"p-{i}") for i in range(4)]
    assert judged_model_compare(four) == "allow_compare"


def test_no_default_preselection_and_bound():
    assert judged_model_compare([]) == "refuse_empty"
    assert judged_model_compare([_entry()]) == "refuse_single"
    five = [_entry(f"m-{i}", f"p-{i}") for i in range(5)]
    assert judged_model_compare(five) == "refuse_too_many"
    not_picked = [_entry(), _entry("m-b", "p-b", 2.0, False)]
    assert judged_model_compare(not_picked) == \
        "refuse_not_owner_selected"
    dup = [_entry(), _entry()]
    assert judged_model_compare(dup) == "refuse_duplicate_model"


def test_each_model_needs_provider_and_own_cap():
    no_cap = [_entry(), _entry("m-b", "p-b", 0)]
    assert judged_model_compare(no_cap) == "refuse_missing_cap"
    no_provider = [_entry(), _entry("m-b", "", 2.0)]
    assert judged_model_compare(no_provider) == \
        "refuse_missing_provider"


def test_garbage_reads_none_never_runs():
    assert judged_model_compare("m-a,m-b") is None
    assert judged_model_compare([_entry(), "m-b"]) is None
    bad = _entry()
    bad["extra"] = 1
    assert judged_model_compare([_entry(), bad]) is None
    assert judged_model_compare(
        [_entry(cap=True), _entry("m-b", "p-b")]) is None
    assert model_compare_may_run(None) is False


def test_results_labelled_failure_never_substituted():
    ok = [{"model": "m-a", "status": "ok"},
          {"model": "m-b", "status": "failed"}]
    assert judged_model_compare_results(_pair(), ok) == \
        "allow_labelled_results"
    swapped = [{"model": "m-a", "status": "ok"},
               {"model": "m-c", "status": "ok"}]
    assert judged_model_compare_results(_pair(), swapped) == \
        "refuse_substitute_model"
    unlabelled = [{"model": "m-a", "status": "ok"}]
    assert judged_model_compare_results(_pair(), unlabelled) == \
        "refuse_unlabelled_results"
    assert judged_model_compare_results(_pair(), "ok") is None
    assert judged_model_compare_results(
        _pair(), [{"model": "m-a", "status": "maybe"},
                  {"model": "m-b", "status": "ok"}]) is None
