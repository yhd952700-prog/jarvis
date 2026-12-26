from src.common.pagination import paginate, clamp_page


def test_total_and_has_more():
    r = paginate(list(range(120)), limit=50, offset=0)
    assert r["total"] == 120 and r["has_more"] and r["truncated"]
    assert r["next_offset"] == 50 and len(r["items"]) == 50


def test_last_page():
    r = paginate(list(range(120)), limit=50, offset=100)
    assert len(r["items"]) == 20 and not r["has_more"]
    assert r["next_offset"] is None and not r["truncated"]


def test_clamp():
    assert clamp_page(9999, -5) == (500, 0)
    assert clamp_page(None, "x") == (50, 0)


def test_presliced_total():
    r = paginate(list(range(50)), limit=50, offset=50, total=120)
    assert r["has_more"] and r["next_offset"] == 100
