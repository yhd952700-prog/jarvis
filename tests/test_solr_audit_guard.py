from src.common.search_value import (
    commit_may_claim_durable,
    commit_may_claim_searchable,
    judged_index_commit,
)


def test_hard_commit_completed_is_durable_and_searchable():
    assert judged_index_commit(
        "hard", completed=True, searcher_opened=True,
    ) == "durable_searchable"
    assert commit_may_claim_durable(
        "hard", completed=True, searcher_opened=True) is True
    assert commit_may_claim_searchable(
        "hard", completed=True, searcher_opened=True) is True
    # hard commit without opening a searcher: durable, not visible
    assert judged_index_commit(
        "hard", completed=True, searcher_opened=False,
    ) == "durable_not_searchable"
    assert commit_may_claim_durable(
        "hard", completed=True, searcher_opened=False) is True
    assert commit_may_claim_searchable(
        "hard", completed=True, searcher_opened=False) is False


def test_soft_commit_is_searchable_never_durable():
    assert judged_index_commit(
        "soft", completed=True, searcher_opened=True,
    ) == "searchable_not_durable"
    assert commit_may_claim_searchable(
        "soft", completed=True, searcher_opened=True) is True
    # a crash can lose soft-committed docs: never claim saved
    assert commit_may_claim_durable(
        "soft", completed=True, searcher_opened=True) is False
    # soft commit that opened no searcher did nothing at all
    assert judged_index_commit(
        "soft", completed=True, searcher_opened=False,
    ) == "refuse_soft_without_searcher"


def test_uncompleted_or_no_commit_claims_nothing():
    for mode in ("hard", "soft"):
        assert judged_index_commit(
            mode, completed=False, searcher_opened=True,
        ) == "pending_commit"
        assert commit_may_claim_durable(
            mode, completed=False, searcher_opened=True) is False
        assert commit_may_claim_searchable(
            mode, completed=False, searcher_opened=True) is False
    assert judged_index_commit(
        "none", completed=False, searcher_opened=False,
    ) == "uncommitted"
    assert commit_may_claim_durable(
        "none", completed=False, searcher_opened=False) is False


def test_garbage_never_claims_commit():
    for bad in ("HARD", "Soft", "", None, True, 1, "commit"):
        assert judged_index_commit(
            bad, completed=True, searcher_opened=True) is None
        assert commit_may_claim_durable(
            bad, completed=True, searcher_opened=True) is False
    assert judged_index_commit(
        "hard", completed="yes", searcher_opened=True) is None
    assert judged_index_commit(
        "hard", completed=True, searcher_opened="yes") is None
    # "none" cannot be completed: contradiction reads None
    assert judged_index_commit(
        "none", completed=True, searcher_opened=True) is None
