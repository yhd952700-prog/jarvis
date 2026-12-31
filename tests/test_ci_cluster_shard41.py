"""shard41: condition ``value`` is structural, not a sensitive key.

CI 52734254767 test_condition_branch_follows_step_output died in
normalise_definition: the payload judgement treated the exact key
``value`` (edge condition {"field","op","value"}) as a sensitive
plaintext field, so every conditional edge was refused as an
invalid core outcome.  Secret-shaped values and truly sensitive
keys (api_key/password) must still fail closed.
"""

from src.common.workflow_value import workflow_payload_or_none


def _definition(condition):
    return {
        "schema_version": 1,
        "name": "x",
        "description": "",
        "enabled": True,
        "variables": {},
        "nodes": [],
        "edges": [{"from": "a", "to": "b", "condition": condition}],
        "triggers": [{"type": "manual"}],
    }


def test_condition_value_key_kept():
    judged = workflow_payload_or_none(_definition(
        {"field": "steps.task.state", "op": "eq",
         "value": "completed"}))
    assert judged is not None
    assert judged["edges"][0]["condition"]["value"] == "completed"


def test_secret_value_and_sensitive_keys_still_refused():
    assert workflow_payload_or_none(_definition(
        {"field": "a", "op": "eq",
         "value": "sk-" + "a" * 24})) is None
    assert workflow_payload_or_none(
        {"api_key": "x"}) is None
    assert workflow_payload_or_none(
        {"password": "x"}) is None
