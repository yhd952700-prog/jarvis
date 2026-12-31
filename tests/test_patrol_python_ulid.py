from src.common.sortable_id import new_sortable_id, sortable_id_timestamp


def test_new_id_shape_and_timestamp_round_trip():
    value = new_sortable_id(1700000000.5)
    assert isinstance(value, str) and len(value) == 26
    assert sortable_id_timestamp(value) == 1700000000.5
    assert len(new_sortable_id()) == 26


def test_lexicographic_order_matches_time_order():
    early = new_sortable_id(1700000000.0)
    late = new_sortable_id(1700000001.0)
    assert early < late


def test_fail_closed():
    assert new_sortable_id(-1) is None
    assert new_sortable_id(True) is None
    assert new_sortable_id("1700000000") is None
    assert new_sortable_id(float("inf")) is None
    assert new_sortable_id(float("nan")) is None
    assert new_sortable_id(281474976711.0) is None
    assert sortable_id_timestamp("") is None
    assert sortable_id_timestamp(None) is None
    assert sortable_id_timestamp("01hf7yatfmh6phtheez76bgq8p") is None
    assert sortable_id_timestamp("01HF7YATFMNK8V17RWY1AVG38I") is None
    assert sortable_id_timestamp("ZZZZZZZZZZZZZZZZZZZZZZZZZZ") is None
    assert sortable_id_timestamp("has space has space has sp") is None
