from src.common.search_value import (
    document_may_claim_searchable,
    judged_search_visibility,
)

BASE = dict(refresh="deferred", refreshed=True, realtime_get=False)


def test_refreshed_document_is_searchable():
    assert judged_search_visibility(**BASE) == "searchable"
    assert document_may_claim_searchable(**BASE) is True
    for mode in ("wait_for", "immediate", "deferred"):
        assert judged_search_visibility(
            refresh=mode, refreshed=True, realtime_get=False) == "searchable"


def test_written_is_not_searchable_until_refresh():
    assert judged_search_visibility(
        refresh="deferred", refreshed=False,
        realtime_get=False) == "pending_refresh"
    assert document_may_claim_searchable(
        refresh="deferred", refreshed=False, realtime_get=False) is False
    # realtime GET by id works before refresh; search does not
    assert judged_search_visibility(
        refresh="deferred", refreshed=False,
        realtime_get=True) == "get_only_not_searchable"
    assert document_may_claim_searchable(
        refresh="deferred", refreshed=False, realtime_get=True) is False


def test_refresh_claim_without_refresh_is_refused():
    for mode in ("wait_for", "immediate"):
        assert judged_search_visibility(
            refresh=mode, refreshed=False,
            realtime_get=False) == "refuse_unrefreshed"
        assert document_may_claim_searchable(
            refresh=mode, refreshed=False, realtime_get=False) is False


def test_garbage_never_claims_searchable():
    for bad in ("true", "false", "WAIT_FOR", "", None, True, 1):
        assert judged_search_visibility(
            refresh=bad, refreshed=True, realtime_get=False) is None
        assert document_may_claim_searchable(
            refresh=bad, refreshed=True, realtime_get=False) is False
    assert judged_search_visibility(
        refresh="deferred", refreshed="yes", realtime_get=False) is None
    assert judged_search_visibility(
        refresh="deferred", refreshed=True, realtime_get="yes") is None
