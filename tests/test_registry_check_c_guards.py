"""registry-check-c guards: ErrorCodeRegistry residual shapes."""
import pytest

from src.errors.error_codes import (
    ErrorCategory, ErrorCodeRegistry, ErrorDefinition, ErrorSeverity)


def _def(**kw):
    base = dict(code="AUTH_X", category=ErrorCategory.AUTH,
                severity=ErrorSeverity.HIGH,
                message_template="bad {detail}", http_status=401,
                retryable=False)
    base.update(kw)
    return ErrorDefinition(**base)


def test_garbage_definition_rejected():
    r = ErrorCodeRegistry()
    # Construction judgement (definition-check): garbage code
    # refuses at construction, never rides into the registry.
    for kw in (dict(code=["secret"]), dict(code=""),
               dict(code="has space")):
        with pytest.raises(ValueError):
            _def(**kw)
    # Post-construction tampering: register re-judges every
    # field and refuses garbage (registry-check-c contract).
    for field, value in (("category", "auth"), ("severity", "high"),
                         ("http_status", "401"),
                         ("http_status", True), ("http_status", 99),
                         ("http_status", 1000),
                         ("retryable", "false"),
                         ("message_template", {"s": 1}),
                         ("description", ["x"])):
        bad = _def()
        setattr(bad, field, value)
        with pytest.raises(ValueError):
            r.register(bad)
    with pytest.raises(ValueError):
        r.register({"code": "X"})
    assert r.count == 0


def test_register_many_shape():
    r = ErrorCodeRegistry()
    with pytest.raises(ValueError):
        r.register_many("ABC")
    tampered = _def(code="AUTH_Y")
    tampered.http_status = "x"
    with pytest.raises(ValueError):
        r.register_many([_def(), tampered])
    assert r.count == 0  # atomic: no partial registration
    r.register_many([_def(), _def(code="AUTH_Y")])
    assert r.count == 2


def test_read_surface_garbage():
    r = ErrorCodeRegistry()
    r.register(_def())
    assert r.get(["x"]) is None
    assert r.has({"a": 1}) is False
    assert r.unregister(["x"]) is False
    assert r.list_codes("auth") == []
    assert r.list_codes(ErrorCategory.AUTH) == ["AUTH_X"]
    with pytest.raises(KeyError):
        r.create_error(["secret"])
    err = r.create_error("AUTH_X", {"detail": "nope"})
    assert err.http_status == 401 and err.retryable is False


def test_tampered_rows_fail_closed():
    r = ErrorCodeRegistry()
    r.register(_def())
    r._definitions["AUTH_X"].category = "auth"
    r._definitions["BAD"] = {"code": "BAD"}
    assert r.list_codes() == []
    assert r.to_dict() == {}
    with pytest.raises(KeyError):
        r.create_error("AUTH_X")
