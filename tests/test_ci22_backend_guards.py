"""ci22-backend guards: TS string-encoded verdict numbers and
segment-precise secret-key judgement (CI 52133699651 roots)."""
from src.common.aggregate_value import (
    aggregate_decode_num, aggregate_verdict_float)
from src.common.ledger_value import ledger_money_or_none
from src.common.log_value import judged_jsonable


def test_round6_money_string_accepted_garbage_refused():
    assert ledger_money_or_none("0.5") == 0.5
    assert ledger_money_or_none("0") == 0.0
    assert ledger_money_or_none(2) == 2.0
    for bad in ("nan", "inf", "-1", "1e3", "1_000", " 1", "1.", True, None):
        assert ledger_money_or_none(bad) is None, bad


def test_encode_float_string_accepted_garbage_refused():
    assert aggregate_verdict_float({"value": "1.5"}, "value") == 1.5
    assert aggregate_verdict_float({"value": "-0"}, "value") == 0.0
    assert aggregate_verdict_float({"value": "1e-7"}, "value") == 1e-7
    for bad in ("nan", "inf", "1_5", " 1.5", True, None, {"x": 1}):
        assert aggregate_verdict_float({"value": bad}, "value") is None, bad
    assert aggregate_decode_num({"t": "float", "v": "2.5"}) == 2.5
    assert aggregate_decode_num({"t": "float", "v": "nan"}) is None


def test_secret_key_segments_keep_typed_fact_keys():
    cleaned = judged_jsonable({
        "api_key": "S", "password": "S", "access_token": "S",
        "token": "S", "x_token": "S", "client_secret": "S",
        "tokens_in": 5, "tokens_out": 7, "repo_token": 3,
        "source_token": 4, "author": "alice", "authority": "x",
        "nested": {"tokens_cache_read": 1, "secret": "S"},
    })
    assert cleaned == {
        "tokens_in": 5, "tokens_out": 7, "repo_token": 3,
        "source_token": 4, "author": "alice", "authority": "x",
        "nested": {"tokens_cache_read": 1},
    }
