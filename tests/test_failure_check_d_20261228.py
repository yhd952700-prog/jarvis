"""failure-check-d guards: encoded secret keys, encoded/shadow
duplicate params keys, -0.0, total node/text budget, evil methods
container, garbage-prefix record rows, plain row keys."""
import math

from src.common.failure_value import (
    failure_method_or_none,
    failure_params_or_none,
    failure_record_rows,
)


def test_encoded_secret_named_keys_drop():
    assert failure_params_or_none(
        {"api&lowbar;key": "hunter2value"}) == {}
    assert failure_params_or_none(
        {"api%5fkey": "hunter2value"}) == {}
    assert failure_params_or_none(
        {"access&#95;token": "hunter2value"}) == {}
    # benign encoded-looking / count keys keep riding
    assert failure_params_or_none(
        {"token_count": 5, "100% coverage": "ok"}) == {
            "token_count": 5, "100% coverage": "ok"}


def test_encoded_shadow_duplicate_keys_drop_later():
    assert failure_params_or_none({"a": 1, "&#97;": 2}) == {"a": 1}
    assert failure_params_or_none({"a": 1, "ａ": 2}) == {"a": 1}
    assert failure_params_or_none(
        {"café": 1, "cafe": 2}) == {"café": 1}
    # case-only different content keys both ride
    assert failure_params_or_none(
        {"Name": 1, "name": 2}) == {"Name": 1, "name": 2}
    # strict fails closed on a shadow duplicate
    assert failure_params_or_none(
        {"a": 1, "&#97;": 2}, strict=True) is None


def test_negative_zero_normalized():
    out = failure_params_or_none({"x": -0.0, "y": [-0.0]})
    assert out == {"x": 0.0, "y": [0.0]}
    assert math.copysign(1.0, out["x"]) == 1.0
    assert math.copysign(1.0, out["y"][0]) == 1.0


def test_total_node_and_text_budget(monkeypatch=None):
    import src.common.failure_value as fv
    # shrink budgets so the guard stays light under load; the
    # shipped caps are 200k nodes / 8M text chars
    old_nodes, old_text = fv._MAX_PARAMS_NODES, fv._MAX_PARAMS_TEXT_CHARS
    fv._MAX_PARAMS_NODES, fv._MAX_PARAMS_TEXT_CHARS = 5000, 10000
    try:
        big = {f"k{i}": [list(range(100)) for _ in range(100)]
               for i in range(5)}
        assert failure_params_or_none(big, strict=True) is None
        out = failure_params_or_none(big)
        assert out is not None and len(str(out)) < 200_000
        texts = {f"t{i}": "x" * 900 for i in range(12)}
        assert failure_params_or_none(texts, strict=True) is None
        out = failure_params_or_none(texts)
        assert sum(len(v) for v in out.values()) <= 10000
    finally:
        fv._MAX_PARAMS_NODES = old_nodes
        fv._MAX_PARAMS_TEXT_CHARS = old_text


def test_method_container_judged():
    calls = []

    class EvilSet:
        def __contains__(self, item):
            calls.append(item)
            return True
    assert failure_method_or_none("anything", EvilSet()) is None
    assert calls == []
    assert failure_method_or_none("get_user", {"get_user"}) == "get_user"
    assert failure_method_or_none("get_user", ("get_user",)) == "get_user"
    assert failure_method_or_none("nope", {"get_user"}) is None


def test_record_rows_past_garbage_prefix_plain_keys():
    rows = ["junk"] * 100000 + [{"real": 1}]
    assert failure_record_rows(rows) == [{"real": 1}]

    calls = []

    class EvilStr(str):
        def __hash__(self):
            calls.append(1)
            return str.__hash__(self)
    row = {EvilStr("a"): 1}
    calls.clear()  # construction hash is the caller's, not ours
    out = failure_record_rows([row])
    assert calls == []
    assert out == [{"a": 1}]
    assert type(next(iter(out[0]))) is str
