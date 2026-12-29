from src.common.backup_value import (
    backup_may_run, judged_backup_snapshot)

GOOD = dict(space="space-a", source_id="src-1",
            repository_id="repo-1", backend="local",
            encryption_on=True, owner_holds_key=True,
            retention_days=30, prune_planned=False,
            prune_approved=False, remote_approved=False,
            restore_drill_proven=True, check_planned=True,
            append_only=True)


def test_good_snapshot():
    assert judged_backup_snapshot(**GOOD) == "backup_snapshot"
    assert backup_may_run(**GOOD) is True


def test_plaintext_and_key_refused():
    assert judged_backup_snapshot(
        **{**GOOD, "encryption_on": False}) == \
        "refuse_plaintext_repository"
    assert judged_backup_snapshot(
        **{**GOOD, "owner_holds_key": False}) == \
        "refuse_key_not_owner_held"
    assert judged_backup_snapshot(**{**GOOD, "space": "*"}) == \
        "refuse_wildcard_space"


def test_remote_and_prune_need_approval():
    assert judged_backup_snapshot(
        **{**GOOD, "backend": "s3"}) == \
        "refuse_remote_not_approved"
    assert judged_backup_snapshot(
        **{**GOOD, "backend": "s3", "remote_approved": True}) == \
        "backup_snapshot"
    assert judged_backup_snapshot(
        **{**GOOD, "prune_planned": True}) == \
        "refuse_prune_not_approved"


def test_undrilled_unchecked_refused():
    # A backup never restore-drilled is a hope, not a backup.
    assert judged_backup_snapshot(
        **{**GOOD, "restore_drill_proven": False}) == \
        "refuse_restore_undrilled"
    assert judged_backup_snapshot(
        **{**GOOD, "check_planned": False}) == \
        "refuse_check_not_planned"
    assert judged_backup_snapshot(
        **{**GOOD, "retention_days": 3650}) == "backup_snapshot"
    assert judged_backup_snapshot(
        **{**GOOD, "retention_days": 3651}) == \
        "refuse_retention_unbounded"


def test_garbage_never_runs():
    for bad in ({"retention_days": True}, {"encryption_on": 1},
                {"backend": "carrier-pigeon"}, {"space": 7},
                {"append_only": None}):
        assert judged_backup_snapshot(**{**GOOD, **bad}) is None
        assert backup_may_run(**{**GOOD, **bad}) is False
