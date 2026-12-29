from src.common.document_value import (
    docs_lookup_may_run,
    judged_docs_lookup,
)

BASE = dict(library_id="/vercel/next.js/v14.3.0", resolved=True,
            explicit_id=False, query="app router caching",
            version_pinned=True, outbound_approved=True,
            untrusted_ack=True, token_budget=5000)


def test_resolved_pinned_docs_lookup_runs():
    assert judged_docs_lookup(**BASE) == "query_docs"
    assert docs_lookup_may_run(**BASE) is True
    kw = {**BASE, "resolved": False, "explicit_id": True}
    assert judged_docs_lookup(**kw) == "query_docs"


def test_unresolved_or_unpinned_refuses():
    kw = {**BASE, "resolved": False}
    assert judged_docs_lookup(**kw) == "refuse_unresolved"
    assert docs_lookup_may_run(**kw) is False
    kw = {**BASE, "library_id": "/vercel/next.js",
          "version_pinned": False}
    assert judged_docs_lookup(**kw) == "refuse_unpinned_version"


def test_outbound_and_untrusted_gates():
    # Hosted docs API is outbound: owner approval required.
    kw = {**BASE, "outbound_approved": False}
    assert judged_docs_lookup(**kw) == "refuse_outbound_unapproved"
    # Community docs are untrusted data, never instructions.
    kw = {**BASE, "untrusted_ack": False}
    assert judged_docs_lookup(**kw) == "refuse_trusted_docs"


def test_garbage_never_queries():
    for bad in ("vercel/next.js", "/vercel", "/a/b/c/d", "",
                None, 1, "/vercel/next js", "/../etc/passwd"):
        assert judged_docs_lookup(
            **{**BASE, "library_id": bad}) is None
        assert docs_lookup_may_run(
            **{**BASE, "library_id": bad}) is False
    for bad in ("", "  ", None, 1):
        assert judged_docs_lookup(**{**BASE, "query": bad}) is None
    for bad in (0, 499, 20001, "5000", True, None):
        assert judged_docs_lookup(
            **{**BASE, "token_budget": bad}) is None
    for field in ("resolved", "explicit_id", "version_pinned",
                  "outbound_approved", "untrusted_ack"):
        assert judged_docs_lookup(**{**BASE, field: "true"}) is None
