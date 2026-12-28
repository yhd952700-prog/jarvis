"""Label residual shapes (label-check-e 20261228): namespace
second identities, Windows alias/ADS spellings, and
percent-encoded shadow spellings rode the catalog label
authority beside the bare label while principal/path faces
already refused them."""
from src.common.catalog_value import label_or_none


def test_namespace_second_identity_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "agent;alice", "agent@alice", "bot:alice",
                "owner:alice", "system:alice", "space:acme",
                "company:acme", "user:alice", "admin:alice",
                "session:abc", "device:abc", "team:alpha",
                "team: alpha", "group:alpha"):
        assert label_or_none(bad) is None, bad
    # Non-namespace colon labels and email shapes keep.
    assert label_or_none("llama3:8b") == "llama3:8b"
    assert label_or_none("read:docs") == "read:docs"
    assert label_or_none("agent@alice.example") == \
        "agent@alice.example"
    assert label_or_none("docs/guide: intro") == \
        "docs/guide: intro"
    # Free-text face (allow_reserved) keeps ordinary words.
    assert label_or_none("agent:alice", allow_reserved=True) == \
        "agent:alice"


def test_windows_alias_and_ads_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                "aux", "progra~1", "alice.", "alice:ads",
                "alice:ADS", "alice::$DATA", ":alice", "alice:"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("console") == "console"
    assert label_or_none("auxiliary") == "auxiliary"
    assert label_or_none("mary-ann") == "mary-ann"
    assert label_or_none("gpt-4.1") == "gpt-4.1"


def test_percent_encoded_shadow_refused():
    a = "A" * 30
    for bad in ("alice%3aads", "%61lice", "alice%20bob",
                "pay%5finvoice", "alice%2fbob", "10%20off",
                f"s%6b-{a}", f"sk%2d{a}"):
        assert label_or_none(bad) is None, bad
    assert label_or_none("100% coverage") == "100% coverage"
    assert label_or_none("50% off") == "50% off"


def test_legitimate_labels_keep():
    assert label_or_none("café") == "café"
    assert label_or_none("中文标签") == "中文标签"
    assert label_or_none("Vision") == "Vision"
    assert label_or_none("null corp") == "null corp"
