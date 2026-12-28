"""model-check-h guards: case-shadow duplicates, split-secret
params, traversal identities, tampered registry timestamps,
negative discovery timeout."""
import math
from datetime import datetime, timedelta, timezone

from src.common import model_value as m

TOK = "A" * 30


def test_tags_benchmarks_case_shadow_one_copy():
    assert m.model_tags_or_empty(
        ["Vision", "VISION", "vision", "audio"]) == ["Vision", "audio"]
    out = m.model_benchmarks_or_empty(
        {"MMLU": 1, "mmlu": 2, "A B": 3, "a b": 4})
    assert out == {"MMLU": 1.0, "A B": 3.0}


def test_params_split_secret_and_shadow_keys():
    for s in ("s.k-", "s@k-", "sk_-", "sk#-", "ghp/."):
        assert m.judged_model_params({"x": s + TOK}) is None, s
    assert m.judged_model_params({"a": 1, "A": 2}) is None
    assert m.judged_model_params({"x": {"a": 1, "Ａ": 2}}) is None
    assert m.judged_model_params({"x": "́abc"}) is None
    assert m.judged_model_params({"model": "gpt-5"}) == {"model": "gpt-5"}
    assert m.judged_model_params(
        {"note": "docs/guide: intro"}) == {"note": "docs/guide: intro"}


def test_identity_traversal_refused():
    for s in ("../alice", "a/../b", "a\\b", "/alice", "alice/",
              "a//b", "./alice", "a/./b"):
        assert m.model_id_or_none(s) is None, s
        assert m.model_owner_or_none(s) is None, s
    assert m.model_id_or_none("openai/gpt-4") == "openai/gpt-4"
    assert m.model_id_or_none("meta-llama/Llama-3") == "meta-llama/Llama-3"
    assert m.model_owner_or_none("alice@example.com") == "alice@example.com"


def test_registry_tampered_timestamps_refused():
    from src.model_gateway.model_registry import GatewayRegisteredModel
    g = GatewayRegisteredModel(
        model_id="gpt-4", provider="openai", model_name="GPT")
    now = datetime.now(timezone.utc)
    for created, seen in (
            (now + timedelta(days=365), now + timedelta(days=365)),
            (datetime(1990, 1, 1, tzinfo=timezone.utc), now),
            (now, now - timedelta(days=1)),
            (now.replace(tzinfo=None), now)):
        g.created_at, g.last_seen = created, seen
        try:
            g.to_dict()
        except ValueError:
            pass
        else:
            raise AssertionError((created, seen))
    g.created_at = g.last_seen = now
    assert g.to_dict()["model_id"] == "gpt-4"


def test_discovery_timeout_positive_only():
    assert m.discovery_timeout_or_none(
        {"kind": "number", "value": -5}, -5) is None
    assert m.discovery_timeout_or_none(
        {"kind": "number", "value": 0}, 0) is None
    out = m.discovery_timeout_or_none({"kind": "number", "value": 5}, 5)
    assert out == 5.0 and math.copysign(1.0, out) > 0
