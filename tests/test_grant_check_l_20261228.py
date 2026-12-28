"""Grant-check-l 2026-12-28: entity/wrapped/edge second
identity on grant+permission faces, encoded split secret in
reason/evidence.  Judgement delegates to principal_names
identity_shape/edge authority; no second table."""
from src.common.grant_value import (
    consent_evidence_or_none, grant_id_or_none, grant_ids_or_none,
    grant_reason_or_none, stored_grant_ids)
from src.common.permission_value import (
    actor_or_none, id_or_none, name_or_none, operation_or_none,
    tool_name_or_none)

SECRET = "a" * 24


def test_entity_wrapped_edge_grant_identity_refused():
    for bad in ("&#97;lice", "&#x61;lice", "&amp;#97;lice",
                "(alice)", "[alice]", "{alice}", '"alice"',
                "'alice'", "<alice>", ".alice", "-alice",
                "_alice", "alice-", "alice_", "alice,",
                "alice!", "alice;", "alice:ads.txt",
                "alice:$data.txt", "a..b", "(null)"):
        assert grant_id_or_none(bad) is None, bad
    assert grant_ids_or_none(["alice", "(alice)"]) is None
    assert stored_grant_ids(["alice", "&#97;lice"]) == ["alice"]
    for good in ("alice", "*", "agent-alice", "alice@example.com",
                 "café", "llama3:8b", "marketing emails",
                 "100% coverage", "1.0", "task-1", "café ★"):
        assert grant_id_or_none(good) == good, good


def test_permission_faces_same_identity_judgement():
    for bad in ("&#97;lice", "(alice)", ".alice", "alice,",
                "alice:ads.txt", "a..b"):
        assert id_or_none(bad) is None, bad
        assert actor_or_none(bad) is None, bad
        assert actor_or_none("bot:" + bad) is None, bad
    for bad in ("&#97;lice/search", "(alice)/search",
                ".alice/search", "alice:ads.txt"):
        assert tool_name_or_none(bad) is None, bad
    for bad in ("&#112;ayment", "(payment)", ".payment",
                "payment,", "pay..ment"):
        assert operation_or_none(bad) is None, bad
    # Profile/policy name is display text: wrapped ordinary
    # words keep, entity/ADS/wrapped-reserved refuse.
    assert name_or_none("[draft] report") == "[draft] report"
    assert name_or_none("(usd) price") == "(usd) price"
    for bad in ("&#97;lice", "alice:ads.txt", "(null)"):
        assert name_or_none(bad) is None, bad
    for good in ("alice", "vault/entry", "mcp:search"):
        assert tool_name_or_none(good) == good, good
    assert operation_or_none("payment") == "payment"
    assert actor_or_none("bot:alice") == "bot:alice"


def test_encoded_split_secret_reason_evidence_refused():
    for bad in ("&#115;k-" + SECRET, "%73k-" + SECRET,
                "&#115;&#107;&#45;" + SECRET,
                "%73%6b%2d" + SECRET, "s%6b-" + SECRET,
                r"\u0073k-" + SECRET, r"\x73k-" + SECRET):
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 1024) is None, bad
        assert grant_id_or_none(bad) is None, bad
    for good in ("docs/guide: intro", "100% coverage",
                 "rock & roll", "approved by alice"):
        assert grant_reason_or_none(good) == good, good
