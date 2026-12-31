"""backup-check-l: space namespace/leet id, Chinese-bracket
wrapped and fullwidth-separator path segment."""
from src.common.backup_value import (
    judged_backup_id, judged_backup_manifest,
    judged_backup_path, judged_backup_sources,
    judged_exclude_names)

H = "a" * 64


def test_space_namespace_leet_id_refused():
    for bad in ("lead human密alice", "team nu11",
                "teacher account:alice"):
        assert judged_backup_id(bad) is None, bad
        assert judged_exclude_names([bad]) is None, bad
    for keep in ("Alice Smith", "café ★", "alice",
                 "alice@example.com", "mary-ann", "资料"):
        assert judged_backup_id(keep) == keep, keep


def test_chinese_bracket_path_segment_refused():
    for bad in ("docs/【alice】.txt", "docs/《alice》.txt",
                "docs/「alice」.txt", "docs/〔alice〕.txt",
                "【docs】/guide.txt"):
        assert judged_backup_path(bad) is None, bad
        assert judged_backup_manifest({bad: H}) is None, bad
        assert judged_backup_sources([bad]) is None, bad
    for keep in ("docs/alice.txt", "docs/café.txt",
                 "docs/资料.txt", "docs/password-manager.txt",
                 "docs/null.txt", "my docs/guide.txt"):
        assert judged_backup_path(keep) is not None, keep
        assert judged_backup_manifest({keep: H}) == {keep: H}


def test_fullwidth_separator_path_segment_refused():
    for bad in ("docs/alice：bob.txt", "docs/alice／bob.txt",
                "docs/alice＼bob.txt", "docs/alice－bob.txt",
                "docs/alice＿bob.txt", "docs/alice．bob.txt"):
        assert judged_backup_path(bad) is None, bad
        assert judged_backup_manifest({bad: H}) is None, bad
    for keep in ("docs/alice-bob.txt", "docs/alice_bob.txt",
                 "docs/alice.bob.txt", "docs/mary-ann.txt"):
        assert judged_backup_path(keep) is not None, keep
