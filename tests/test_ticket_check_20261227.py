"""ticket-check 20261227: ticket adapter/store shapes fail closed."""
from __future__ import annotations

import json

import pytest

SECRET = {"api_key": "SECRET123"}


def test_envelope_build_judged():
    from src.dual_engine import support_ticket as st

    assert st.envelope_space_id(SECRET) == "global_legacy"
    assert st.envelope_space_id("x" * 100000) == "global_legacy"
    assert st.envelope_space_id("space-1") == "space-1"
    for bad in (["create"], "evilSECRET"):
        with pytest.raises(st.SupportTicketContractError) as exc:
            st.build_request(bad, "global_legacy", {})
        assert "SECRET" not in str(exc.value)
    with pytest.raises(st.SupportTicketContractError):
        st.build_request("create", "global_legacy", "abc")
    req = st.build_request("create", "global_legacy",
                           {"api_key": "SECRET123", "subject_empty": False})
    assert req["params"] == {"subject_empty": False}
    with pytest.raises(Exception):
        st.build_request("create", "x" * 100000, {})
    with pytest.raises(Exception):
        st.build_request("create", SECRET, {})


def test_unwrap_client_sidecar_judged():
    from src.dual_engine import support_ticket as st

    for bad in ("x", {"ok": False, "error": "x"},
                {"ok": False, "error": {"name": SECRET,
                                        "message": SECRET}}):
        with pytest.raises(st.SupportTicketContractError) as exc:
            st.unwrap_response(bad)
        assert "SECRET123" not in str(exc.value)
    with pytest.raises(st.SupportTicketRefusalError) as exc:
        st.unwrap_response({"ok": False, "error": {
            "name": "SupportTicketCoreError", "reason": "bad_status",
            "message": "refused"}})
    assert exc.value.reason == "bad_status"

    def boom(request):
        raise RuntimeError("SECRET123")

    with pytest.raises(Exception) as exc:
        st.SupportTicketClient(boom).call("create", "global_legacy", {})
    assert "SECRET123" not in str(exc.value)

    touched = []

    class Fake:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": {"valid": True}}

    with pytest.raises(Exception):
        st.sidecar_transport(Fake())(
            {"space_id": SECRET, "method": "create", "params": SECRET})
    assert touched == []

    class Junk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(Exception):
        st.sidecar_transport(Junk())(
            {"space_id": "global_legacy", "method": "create",
             "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRET123")

    with pytest.raises(Exception) as exc:
        st.sidecar_transport(Boom())(
            {"space_id": "global_legacy", "method": "create",
             "params": {}})
    assert "SECRET123" not in str(exc.value)


def _store(monkeypatch, tmp_path, verdict):
    from src.support import tickets as tk

    path = tmp_path / "tickets.json"
    monkeypatch.setenv("JARVIS_SUPPORT_TICKETS_FILE", str(path))
    monkeypatch.setattr(tk, "_call", verdict)
    return tk, path


def _ok(method, params):
    return {"valid": True, "default_category": "feedback",
            "use_default_category": False, "subject_cap": 200,
            "body_cap": 8000, "category_cap": 64,
            "initial_status": "open", "status": "closed",
            "set_closed": True,
            "order": list(range(len(params.get("items", []))))}


def test_create_shapes_judged(monkeypatch, tmp_path):
    tk, path = _store(monkeypatch, tmp_path, _ok)
    for kwargs in ({"subject": SECRET}, {"subject": "hi", "body": SECRET},
                   {"subject": "hi", "category": SECRET},
                   {"subject": "hi", "reporter": SECRET},
                   {"subject": "hi", "reporter": "r" * 100000}):
        with pytest.raises(ValueError) as exc:
            tk.create_ticket(**kwargs)
        assert "SECRET123" not in str(exc.value)
    assert not path.exists()
    made = tk.create_ticket(subject="hi", reporter="alice")
    assert made["reporter"] == "alice"
    assert "SECRET123" not in path.read_text(encoding="utf-8")


def test_tampered_verdict_and_rows(monkeypatch, tmp_path):
    tk, path = _store(monkeypatch, tmp_path, lambda m, p: "junk")
    with pytest.raises(ValueError):
        tk.create_ticket(subject="hi")
    monkeypatch.setattr(tk, "_call", lambda m, p: {
        "valid": "false", "subject_cap": "x", "body_cap": -1,
        "category_cap": 10 ** 9, "initial_status": SECRET,
        "use_default_category": True, "default_category": SECRET})
    with pytest.raises(ValueError) as exc:
        tk.create_ticket(subject="hi")
    assert "SECRET123" not in str(exc.value)
    assert not path.exists()

    path.write_text(json.dumps(
        ["junk", {"id": "a", "subject": "s", "status": "open",
                  "created_at": "2026", "history": "junk",
                  "reporter": SECRET}, 123]), encoding="utf-8")
    monkeypatch.setattr(tk, "_call", _ok)
    listed = tk.list_tickets()
    assert [t["id"] for t in listed] == ["a"]
    assert "SECRET123" not in json.dumps(listed)
    assert tk.get_ticket("a")["id"] == "a"
    with pytest.raises(tk.TicketNotFound) as exc:
        tk.get_ticket(SECRET)
    assert "SECRET123" not in str(exc.value)
    moved = tk.transition_ticket("a", "closed")
    assert moved["status"] == "closed"
    assert isinstance(moved["history"], list)
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw[0] == "junk" and raw[2] == 123  # stock rows kept
    with pytest.raises(tk.InvalidTicketTransition) as exc:
        tk.transition_ticket("a", SECRET)
    assert "SECRET123" not in str(exc.value)
