"""other簇a3: audit path judgement is per component.

The pytest tmp dir ``test_age_pruning_never_deletes0`` was judged
secret-shaped as whole text, so ``db_path_or_none`` refused the audit
DB under it and the periodic backup snapshot never landed
(test_age_pruning_never_deletes_newest).  Topic directory names are
filenames, not labelled secret text; credential-shaped components
still refuse.
"""
from src.common.audit_value import db_path_or_none, report_dir_or_none

S = "sk-" + "a" * 40


def test_topic_directory_path_keeps():
    p = "/tmp/x/test_age_pruning_never_deletes0/audit.db"
    assert db_path_or_none(p) == p
    d = "/tmp/test_age_pruning_never_deletes0/reports"
    assert report_dir_or_none(d) == d


def test_credential_component_still_refuses():
    assert db_path_or_none(S + ".db") is None
    assert db_path_or_none(f"/tmp/{S}/audit.db") is None
    assert db_path_or_none("/tmp/password=hunter2secretvalue/audit.db") is None
    assert report_dir_or_none(S) is None
