from src.common.secret_value import (
    judged_secret_sync,
    secret_sync_may_run,
)

BASE = dict(
    destination="github",
    environment="production",
    owner_approved=True,
    space_bound=True,
    secret_count=3,
    revocation_named=True,
)


def test_approved_bound_named_sync_runs():
    assert judged_secret_sync(**BASE) == "run_secret_sync"
    assert secret_sync_may_run(**BASE) is True
    for dest in ("vercel", "aws", "kubernetes", "terraform"):
        kw = {**BASE, "destination": dest}
        assert judged_secret_sync(**kw) == "run_secret_sync"
    for env in ("development", "staging"):
        kw = {**BASE, "environment": env}
        assert judged_secret_sync(**kw) == "run_secret_sync"
    for count in (1, 100):
        kw = {**BASE, "secret_count": count}
        assert judged_secret_sync(**kw) == "run_secret_sync"


def test_outbound_sync_without_owner_approval_refuses():
    kw = {**BASE, "owner_approved": False}
    assert judged_secret_sync(**kw) == "refuse_no_owner_approval"
    assert secret_sync_may_run(**kw) is False


def test_unbound_space_or_unnamed_revocation_refuses():
    kw = {**BASE, "space_bound": False}
    assert judged_secret_sync(**kw) == "refuse_unbound_space"
    assert secret_sync_may_run(**kw) is False
    kw = {**BASE, "revocation_named": False}
    assert judged_secret_sync(**kw) == "refuse_no_revocation"
    assert secret_sync_may_run(**kw) is False


def test_unbounded_count_refuses():
    for count in (0, 101, 10000):
        kw = {**BASE, "secret_count": count}
        assert judged_secret_sync(**kw) == "refuse_unbounded_count"
        assert secret_sync_may_run(**kw) is False


def test_garbage_never_syncs():
    for bad in ("GITHUB", "slack", "local_file", "", None, 1, True):
        assert judged_secret_sync(
            **{**BASE, "destination": bad}) is None
        assert secret_sync_may_run(
            **{**BASE, "destination": bad}) is False
    for bad in ("prod", "PRODUCTION", "", None, 1):
        assert judged_secret_sync(
            **{**BASE, "environment": bad}) is None
    for field in ("owner_approved", "space_bound",
                  "revocation_named"):
        for bad in ("yes", 1, None):
            assert judged_secret_sync(
                **{**BASE, field: bad}) is None
    for bad in ("3", 3.0, True, None):
        assert judged_secret_sync(
            **{**BASE, "secret_count": bad}) is None
