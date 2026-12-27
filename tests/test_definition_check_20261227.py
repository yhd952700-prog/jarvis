"""definition-check guards: definition residual shapes fail closed."""
import pytest

from src.dual_engine.computer import ComputerContractError
from src.errors.error_codes import (
    ErrorCategory, ErrorCodeRegistry, ErrorDefinition, ErrorSeverity,
    JarvisErrorCodeError)
from src.workflow.definition import DefinitionError, normalise_definition

SECRET = "SECRET-token-xyz"


class _Client:
    def __init__(self, fn):
        self._fn = fn

    def call(self, *args):
        return self._fn()


def _raise(exc):
    def go():
        raise exc
    return go


def test_normalise_raw_and_contract_errors_neutral_503():
    for exc in (RuntimeError(SECRET), ComputerContractError(SECRET),
                ValueError(SECRET)):
        with pytest.raises(DefinitionError) as caught:
            normalise_definition({}, client=_Client(_raise(exc)))
        assert caught.value.status_code == 503
        assert SECRET not in str(caught.value)


def test_normalise_evil_client_property_503():
    class Evil:
        @property
        def call(self):
            raise RuntimeError(SECRET)
    with pytest.raises(DefinitionError) as caught:
        normalise_definition({}, client=Evil())
    assert caught.value.status_code == 503
    assert SECRET not in str(caught.value)


def test_core_outcome_extra_secret_and_foreign_identity_dropped():
    outcome = {"definition": {
        "name": "flow", "nodes": [], "edges": [], "api_key": SECRET,
        "space_id": "other-space", "owner_account_id": "victim",
        "created_by": "victim",
        "variables": {"api_key": SECRET, "topic": "ok",
                      "nested": {"token": SECRET, "keep": 1}}}}
    got = normalise_definition(
        {}, owner_account_id="owner", created_by="creator",
        client=_Client(lambda: outcome))
    assert "api_key" not in got and "space_id" not in got
    assert got["owner_account_id"] == "owner"
    assert got["created_by"] == "creator"
    assert got["variables"] == {"topic": "ok", "nested": {"keep": 1}}


def _good(code="A_CODE"):
    return ErrorDefinition(code=code, category=ErrorCategory.AUTH,
                           severity=ErrorSeverity.HIGH)


def test_error_definition_direct_garbage_judged():
    with pytest.raises(ValueError) as caught:
        ErrorDefinition(code={"api_key": SECRET},
                        category=ErrorCategory.AUTH,
                        severity=ErrorSeverity.HIGH)
    assert SECRET not in str(caught.value)
    d = ErrorDefinition(code="X_CODE", category="AUTH", severity="high",
                        message_template=["x"], http_status="false",
                        retryable="false", description=[SECRET])
    assert d.category is ErrorCategory.AUTH
    assert d.severity is ErrorSeverity.HIGH
    assert d.http_status == 500 and d.retryable is False
    assert SECRET not in repr(d)


def test_jarvis_error_garbage_never_crashes_or_echoes():
    e = JarvisErrorCodeError(
        error_code=["x"], message={"api_key": SECRET}, category="auth",
        severity="high", details={"api_key": SECRET, "keep": 1},
        http_status="false", retryable="false")
    body = e.to_dict()
    assert SECRET not in repr(body) and SECRET not in repr(e)
    assert body["details"] == {"keep": 1}
    assert body["http_status"] == 500 and body["retryable"] is False
    e.category = "garbage"; e.details = {"api_key": SECRET}
    assert SECRET not in repr(e.to_dict()) and SECRET not in repr(e)


def test_register_many_atomic_no_partial():
    r = ErrorCodeRegistry()
    with pytest.raises(ValueError):
        r.register_many([_good(), _good()])
    assert r.count == 0 and r.list_codes() == []
    r.register(_good("B_CODE"))
    with pytest.raises(ValueError):
        r.register_many([_good("C_CODE"), _good("B_CODE")])
    assert r.list_codes() == ["B_CODE"]


def test_create_error_garbage_params_details_custom():
    r = ErrorCodeRegistry(); r.register(_good())
    e = r.create_error("A_CODE", message_params=[1],
                       details={"api_key": SECRET, "keep": 2},
                       custom_message={"x": SECRET})
    assert SECRET not in repr(e.to_dict())
    assert e.details == {"keep": 2}
    e2 = r.create_error("A_CODE", message_params={"api_key": SECRET})
    assert SECRET not in e2.message


def test_tampered_registry_reads_empty():
    r = ErrorCodeRegistry(); r.register(_good())
    r._definitions = "garbage"
    assert r.count == 0 and r.list_codes() == [] and r.to_dict() == {}
    assert r.get("A_CODE") is None and r.has("A_CODE") is False
    assert r.unregister("A_CODE") is False
