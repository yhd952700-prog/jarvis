"""principal-check-l: namespace/alias/Co-Cn/split-secret/edge-joiner."""
from src.common.principal_names import principal_or_none


def test_namespace_second_identity_refused():
    for name in ("agent:alice", "bot:alice", "space:ops",
                 "owner:alice", "system:root", "company:acme",
                 "user:alice", "admin:alice", "human/alice",
                 "agent/alice", "ａｇｅｎｔ：alice"):
        assert principal_or_none(name) is None, name


def test_windows_alias_and_path_identity_refused():
    for name in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                 "alice.", "a/b", "../alice"):
        assert principal_or_none(name) is None, name


def test_private_use_unassigned_and_edge_joiner_refused():
    for name in ("alice\ue000", "alice\U000f0000",
                 "alice\u0378", "alice\u200d", "\u200dalice",
                 "alice\u200c"):
        assert principal_or_none(name) is None, repr(name)


def test_separator_split_secret_refused():
    token = "A" * 24
    for name in (f"sk-.{token}", f"s.k-{token}", f"sk_-{token}",
                 f"sk·-{token}", "ghp/." + "A" * 36):
        assert principal_or_none(name) is None, name[:12]


def test_legitimate_principals_kept():
    for name in ("alice", "alice smith", "alice@example.com",
                 "café", "中文名", "null corp", "CON corp",
                 "console", "auxiliary", "1.0", "human:alice",
                 "humanity:alice"):
        assert principal_or_none(name) is not None, name
    assert principal_or_none("human:alice") == "alice"
