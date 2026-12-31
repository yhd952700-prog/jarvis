"""Workflow check d: definition adapter + condition + lazy store."""
import pytest

from src.common.workflow_store_lazy import WorkflowStoreLazyMixin
from src.workflow.definition import (
    DefinitionError, evaluate_condition, normalise_definition, start_node_id)


class _Client:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = 0

    def call(self, method, space, params):
        self.calls += 1
        return self.outcome


_GOOD = {"definition": {
    "name": "x", "enabled": True, "variables": {},
    "nodes": [{"id": "start", "type": "start"}],
    "edges": [], "triggers": [{"type": "manual"}]}}


def test_identity_garbage_refused_zero_call():
    client = _Client(_GOOD)
    with pytest.raises(DefinitionError):
        normalise_definition({}, owner_account_id=["SECRET"], client=client)
    with pytest.raises(DefinitionError):
        normalise_definition({}, created_by={"k": "SECRET"}, client=client)
    assert client.calls == 0


def test_client_garbage_and_outcome_shape_fail_closed():
    with pytest.raises(DefinitionError) as exc:
        normalise_definition({}, client="garbage")
    assert exc.value.status_code == 503
    for bad in ({"definition": {"nodes": "garbage"}},
                {"definition": {"nodes": [], "edges": [], "enabled": "false"}},
                {"definition": {"nodes": [], "edges": [], "name": ["SECRET"]}},
                {"definition": {"nodes": [{}] * 201, "edges": []}},
                {"definition": None}, None, "garbage"):
        with pytest.raises(DefinitionError) as exc:
            normalise_definition({}, client=_Client(bad))
        assert exc.value.status_code == 503
        assert "SECRET" not in str(exc.value)
    assert normalise_definition({}, client=_Client(_GOOD))["name"] == "x"


def test_condition_false_spellings_and_bool_eq():
    for value in ("false", "False", "0", "no", "off", "", 0, False, None):
        assert evaluate_condition(
            {"field": "a", "op": "truthy"}, {"a": value}) is False
        assert evaluate_condition(
            {"field": "a", "op": "falsy"}, {"a": value}) is True
    assert evaluate_condition({"field": "a", "op": "truthy"}, {"a": "yes"})
    assert evaluate_condition({"field": "a", "op": "truthy"}, {"a": "hello"})
    assert not evaluate_condition(
        {"field": "a", "op": "eq", "value": True}, {"a": 1})
    assert not evaluate_condition(
        {"field": "a", "op": "ne", "value": True}, {"a": 1}) is False


def test_start_node_id_bounded():
    with pytest.raises(DefinitionError):
        start_node_id({"nodes": [{"type": "start", "id": "x" * 100000}]})
    assert start_node_id(
        {"nodes": [{"type": "start", "id": "start"}]}) == "start"


def test_lazy_store_garbage_reads_none():
    class Svc(WorkflowStoreLazyMixin):
        pass

    for garbage in ("garbage", 123, [], {}, object()):
        svc = Svc()
        svc._workflow_store = garbage
        assert svc._store() is None

    class Store:
        def create_approval(self, **kw):
            return {}

        def get_approval(self, approval_id):
            return None

    svc = Svc()
    svc._workflow_store = Store()
    assert svc._store() is svc._workflow_store
