"""router-check e guards: sensitive routing residual shapes."""
import pytest

from src.ai import sensitive_routing as sr


def test_sensitivity_marks_fail_closed():
    # high/confidential marks must hold locally, never cloud
    assert sr.resolve_sensitivity("high") == "sensitive"
    assert sr.resolve_sensitivity(metadata={"sensitivity": "confidential"}) == "sensitive"
    assert sr.resolve_sensitivity(metadata={"sensitivity": "private"}) == "sensitive"
    assert sr.resolve_sensitivity(1) == "sensitive"
    assert sr.resolve_sensitivity("false") is None
    assert sr.resolve_sensitivity(metadata={"sensitive": "false"}) is None
    # cyclic / evil metadata must not crash the route
    cyc = {}
    cyc["metadata"] = cyc
    assert sr.resolve_sensitivity(metadata=cyc) is None

    class Evil(dict):
        def __contains__(self, k):
            raise RuntimeError("secret-x")

    assert sr.resolve_sensitivity(metadata=Evil()) is None


def test_ollama_status_shapes():
    # bare string models is one model, not per-char fake list
    s = sr.OllamaStatus(sr.OllamaState.AVAILABLE, "qwen:3b")
    assert s.payload()["models"] == ["qwen:3b"] and s.available
    # value-string state normalised, garbage rejected neutrally
    assert sr.OllamaStatus("available", ("m",)).available
    with pytest.raises(ValueError):
        sr.OllamaStatus(["available"])
    with pytest.raises(ValueError):
        sr.OllamaStatus(sr.OllamaState.AVAILABLE, [123])
    # available state with no models is not available
    assert not sr.OllamaStatus(sr.OllamaState.AVAILABLE, ()).available


def test_probe_ollama_shapes():
    # fetch bare string = one model; garbage rows skipped
    s = sr.probe_ollama(installed=True, fetch=lambda u: "qwen:3b")
    assert s.available and s.models == ("qwen:3b",)
    s = sr.probe_ollama(installed=True, fetch=lambda u: [123, None, "m"])
    assert s.models == ("m",)
    # installed="false" never reads installed
    def boom(u):
        raise ConnectionError()
    assert sr.probe_ollama(installed="false", fetch=boom).state \
        == sr.OllamaState.NOT_INSTALLED
    # non-callable fetch / garbage base_url fail closed, no crash
    assert sr.probe_ollama(installed=True, fetch="x").state \
        == sr.OllamaState.INSTALLED_NOT_RUNNING
    assert sr.probe_ollama(installed=False, base_url=["x"]).state \
        == sr.OllamaState.NOT_INSTALLED


def test_audit_bounded_and_clean():
    sr.clear_audit()
    sr.record_audit({"event": "held", "api_key": "secret-x", "n": 1})
    recs = sr.audit_records()
    assert recs and "secret-x" not in str(recs)
    recs[0]["event"] = "mutated"
    assert sr.audit_records()[0]["event"] == "held"
    with pytest.raises(ValueError):
        sr.record_audit("not-a-dict")
    sr.clear_audit()
