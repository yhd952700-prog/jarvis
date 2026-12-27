"""Template-check guards (2026-12-27): residual template shapes fail closed."""
import pytest

import src.ai.external_requests as er
from src.errors.error_codes import (
    ErrorCategory, ErrorDefinition, ErrorSeverity)

CAT = [{"sku": "W1", "name": "widget", "keywords": ["widget"],
        "unit_cost": "10", "list_price": "100", "moq": 1, "unit": "pc"}]
LINES = [{"name": "widget", "unit_price": "100.00", "unit": "pc", "qty": 2}]


def _err(template):
    return ErrorDefinition(code="X", category=ErrorCategory.INTERNAL,
                           severity=ErrorSeverity.MEDIUM,
                           message_template=template)


@pytest.mark.parametrize("template", [
    {"secret": "tok"}, 123, True, ["{name}"],
    "{name:>999999999}", "{name:{width}}", "{name.__class__}",
])
def test_external_configure_garbage_template_rejected(tmp_path, template):
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp", name="t", catalog=CAT,
                             draft_template=template,
                             path=tmp_path / "s.json")


@pytest.mark.parametrize("template", [
    {"secret": "tok"}, "{name.__class__} {lines}", "{name:>9999999}",
    "{unknown} {lines}", 123,
])
def test_external_tampered_template_falls_back(template):
    body = er._draft_body({"draft_template": template},
                          {"name": "Ann"}, LINES)
    assert "USD 100.00" in body
    assert "tok" not in body and "__class__" not in body
    assert "<class" not in body and len(body) < 5000


def test_external_good_template_still_renders():
    body = er._draft_body(
        {"draft_template": "{greeting}\n{lines}\n{name}"},
        {"name": "Ann"}, LINES)
    assert "USD 100.00" in body and "Ann" in body


def test_error_template_garbage_fail_closed():
    assert _err({"secret": "tok"}).format_message() == "An error occurred"
    assert "tok" not in _err("hi {detail}").format_message(
        detail={"secret": "tok"})
    assert "<class" not in _err("{detail.__class__}").format_message(
        detail="x")
    assert _err("{detail:zzz}").format_message(detail=1)
    assert len(_err("{detail:>9999999}").format_message(detail="x")) < 5000
    assert "nan" not in _err("{detail}").format_message(
        detail=float("nan")).lower()


def test_error_template_good_and_missing_unchanged():
    assert _err("Parameter '{name}' bad: {reason}").format_message(
        name="email", reason="bad") == "Parameter 'email' bad: bad"
    assert "Error:" in _err("Error: {missing_var}").format_message()


# --- template-check-b: routine template library shapes ---

class _TplStore:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []
        self.owners = None

    def list_routines(self, owners=None, limit=500):
        self.owners = owners
        return self.rows

    def create_routine(self, **kw):
        self.calls.append(("create", kw))
        return {"routine_id": "r1"}

    def update_routine(self, rid, enabled=None):
        self.calls.append(("update", rid, enabled))


def _fake_judge(monkeypatch, matched=-1):
    from src.tasks import briefing as B

    def fake(method, params):
        if method == "templates":
            return {"states": [
                {"template_index": i,
                 "matched": matched if i == 0 else -1}
                for i in range(len(params["templates"]))]}
        if method == "template_states":
            return {"states": [
                {"template_index": r["template_index"],
                 "state": "enabled" if r["enabled"] else "disabled"}
                for r in params["rows"]]}
        if method == "template_set":
            if not any(params["template_eq"]):
                return {"action": "unknown_template", "state": "unknown",
                        "matched": -1, "update_enabled": False}
            on = params["enabled_truthy"]
            return {"action": "create_then_update" if on else "not_created",
                    "state": "enabled" if on else "not_created",
                    "matched": -1, "update_enabled": on}
        raise AssertionError(method)

    monkeypatch.setattr(B, "_judge", fake)
    return B


@pytest.mark.parametrize("enabled", ["false", "true", 1, {"x": 1}, None])
def test_routine_template_enabled_only_real_true(monkeypatch, enabled):
    B = _fake_judge(monkeypatch)
    store = _TplStore([])
    out = B.set_template_enabled(
        store, "owner", created_by="owner",
        template_id="morning_briefing", enabled=enabled)
    assert out["state"] == "not_created"
    assert store.calls == []


def test_routine_template_container_id_no_echo(monkeypatch):
    B = _fake_judge(monkeypatch)
    with pytest.raises(ValueError) as exc:
        B.set_template_enabled(
            _TplStore([]), "owner", created_by="owner",
            template_id={"api_key": "SECRET"}, enabled=True)
    assert "SECRET" not in str(exc.value)


def test_routine_template_container_owner_not_sent(monkeypatch):
    B = _fake_judge(monkeypatch)
    store = _TplStore([])
    B.list_template_states(store, {"api_key": "SECRET"})
    assert "SECRET" not in repr(store.owners)


def test_routine_template_bad_rows_do_not_crash(monkeypatch):
    B = _fake_judge(monkeypatch, matched=0)
    rows = ["junk",
            {"action_kind": "chat_message", "name": "晨间简报",
             "enabled": "false", "routine_id": {"k": "SECRET"}}]
    states = B.list_template_states(_TplStore(rows), "owner")
    assert "SECRET" not in repr(states)


def test_routine_template_real_enable_still_works(monkeypatch):
    B = _fake_judge(monkeypatch)
    store = _TplStore([])
    out = B.set_template_enabled(
        store, "owner", created_by="owner",
        template_id="morning_briefing", enabled=True)
    assert out["state"] == "enabled"
    assert store.calls[-1] == ("update", "r1", True)
