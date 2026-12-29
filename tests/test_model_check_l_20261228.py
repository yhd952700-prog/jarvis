"""model-check-l guards: labelled PII label/tags/params, space shadow, bare-email params."""
from src.common import model_value as m


def test_labelled_pii_label_refused():
    for v in ("身份证号-110101199001011234", "magic_link-abc123",
              "取件码-123456", "invite_code-abc123", "信用分-750"):
        assert m.model_label_or_none(v) is None, v
        assert m.model_id_or_none(v) is None, v
    for v in ("My Model", "password manager", "gpt-4o", "magic_link",
              "token_count", "alice@example.com", "café"):
        assert m.model_label_or_none(v) == v, v


def test_labelled_pii_tags_dropped():
    assert m.model_tags_or_empty(
        ["身份证号-110101199001011234", "vision"]) == ["vision"]
    assert m.model_tags_or_empty(["magic_link-abc123", "vision"]) == ["vision"]


def test_space_shadow_refused_sentinel_kept():
    for v in ("[alice]", "alice•bob", "subject:alice", "gl0bal_legacy",
              "human密alice"):
        assert m.judged_model_space(v) is None, v
    assert m.judged_model_space("global_legacy") == "global_legacy"
    assert m.judged_model_space("alice") == "alice"
    assert m.judged_model_space("alice@example.com") == "alice@example.com"


def test_params_labelled_pii_refused_bare_email_kept():
    assert m.judged_model_params(
        {"author": "身份证号-110101199001011234"}) is None
    assert m.judged_model_params({"author": "magic_link-abc123"}) is None
    assert m.judged_model_params(
        {"author": "alice@example.com"}) == {"author": "alice@example.com"}
    assert m.judged_model_params({"author": "alice"}) == {"author": "alice"}
