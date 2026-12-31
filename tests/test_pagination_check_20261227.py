"""pagination-check 2026-12-27 guards: external adapter pagination
params + Stripe page envelope judged fail-closed (page_value)."""
import pytest

SECRET = {"s": "SECRET"}


def _gh():
    from src.integrations.github_adapter import GitHubAdapter
    g = GitHubAdapter.__new__(GitHubAdapter)
    seen = {}
    g._api_call = lambda m, p, params=None: seen.update(params or {}) or []
    return g, seen


def _gl():
    from src.integrations.gitlab_adapter import GitlabAdapter
    g = GitlabAdapter.__new__(GitlabAdapter)
    seen = {}
    g._api_call = lambda m, p, params=None: seen.update(params or {}) or []
    return g, seen


def test_github_per_page_page_judged():
    g, seen = _gh()
    for pp, pg in [(10**9, 1), (0, 1), ("30", 1), (True, 1), (SECRET, 1),
                   (30, 0), (30, -1), (30, SECRET), (30, 1.5), (30, True)]:
        seen.clear()
        with pytest.raises(ValueError) as e:
            g.list_repositories(per_page=pp, page=pg)
        assert "SECRET" not in str(e.value)
        assert seen == {}
    g.list_repositories(per_page=100, page=2)
    assert seen["per_page"] == 100 and seen["page"] == 2


def test_gitlab_per_page_page_judged():
    g, seen = _gl()
    for pp, pg in [(101, 1), (SECRET, 1), (20, 0), (20, SECRET)]:
        seen.clear()
        with pytest.raises(ValueError) as e:
            g.list_projects(per_page=pp, page=pg)
        assert "SECRET" not in str(e.value)
        assert seen == {}
    g.list_projects(per_page=100, page=1)
    assert seen["per_page"] == 100


def test_figma_page_size_cursor_judged():
    from src.integrations.figma_adapter import FigmaAdapter
    f = FigmaAdapter.__new__(FigmaAdapter)
    seen = {}
    f._api_call = lambda p, params=None: seen.update(params or {}) or {}
    for ps, cur in [(SECRET, None), (10**9, None), (0, None),
                    (30, SECRET), (30, "x" * 100000)]:
        seen.clear()
        with pytest.raises(ValueError) as e:
            f.get_team_components("t", page_size=ps, cursor=cur)
        assert "SECRET" not in str(e.value)
        assert seen == {}
    f.get_team_components("t", page_size=30, cursor="abc")
    assert seen == {"page_size": 30, "cursor": "abc"}


def _stripe(result):
    from src.integrations.stripe_adapter import StripeAdapter
    s = StripeAdapter.__new__(StripeAdapter)
    s._cached_customers = {}
    s._cached_products = {}
    seen = {}
    def api(ep, params=None, **kw):
        seen.update(params or {})
        return result
    s._api_call = api
    return s, seen


def test_stripe_limit_cursor_kwargs_judged():
    s, seen = _stripe({"data": [], "has_more": False})
    for kw in [dict(limit=10**9), dict(limit=0), dict(limit=SECRET),
               dict(limit=True), dict(starting_after=SECRET),
               dict(starting_after="x" * 100000),
               dict(evil=SECRET)]:
        seen.clear()
        with pytest.raises(ValueError) as e:
            s.list_customers(**kw)
        assert "SECRET" not in str(e.value)
        assert seen == {}


def test_stripe_page_envelope_judged():
    s, _ = _stripe({"data": {"s": "SECRET"}, "has_more": "false",
                    "url": SECRET})
    r = s.list_customers()
    assert r["customers"] == []
    assert r["has_more"] is False
    assert r["url"] == ""
    s, _ = _stripe({"data": [{"id": "cus_1"}, "junk", 3],
                    "has_more": True, "url": "/v1/customers"})
    r = s.list_customers(limit=100, starting_after="cus_0")
    assert [c.id for c in r["customers"]] == ["cus_1"]
    assert r["has_more"] is True and r["url"] == "/v1/customers"
    # non-dict result never crashes / fake page
    s, _ = _stripe("junk")
    r = s.list_products()
    assert r["products"] == [] and r["has_more"] is False


def test_page_value_authority():
    from src.common.page_value import (
        page_cursor_or_raise, page_envelope, page_number_or_raise,
        per_page_or_raise)
    assert per_page_or_raise(100, 100) == 100
    assert page_number_or_raise(1) == 1
    assert page_cursor_or_raise("abc") == "abc"
    rows, has_more, url = page_envelope(
        {"data": [{"a": 1}, "x"], "has_more": 1, "url": 3})
    assert rows == [{"a": 1}] and has_more is False and url == ""
