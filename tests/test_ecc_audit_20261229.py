from src.common.instinct_value import judged_instincts


def test_cap_and_confidence_gate():
    items = [{"text": f"i{n}", "confidence": 0.7 + n / 100} for n in range(10)]
    got = judged_instincts(items)
    assert len(got) == 6
    assert got[0]["confidence"] >= got[-1]["confidence"]


def test_garbage_dropped():
    items = [
        {"text": "ok", "confidence": 0.9},
        {"text": "bool", "confidence": True},
        {"text": "str", "confidence": "0.99"},
        {"text": "low", "confidence": 0.69},
        {"text": "over", "confidence": 1.5},
        {"text": "  ", "confidence": 0.99},
        {"text": "nan", "confidence": float("nan")},
        "junk", None,
    ]
    got = judged_instincts(items)
    assert [g["text"] for g in got] == ["ok"]


def test_never_policy_and_bad_container():
    got = judged_instincts([{"text": "x", "confidence": 1}])
    assert got[0]["policy"] is False
    assert judged_instincts("nope") == []
    assert judged_instincts(None) == []
