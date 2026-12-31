"""google-check-b residual guard: sheets token pinning, gate tamper,
count crash, secret cells, error echo, strict response JSON."""
import httpx
import pytest

from src.common.google_value import gw_count_value, gw_sheet_values, gw_values_or_raise
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.google_sheets_adapter import (
    GoogleSheetsAdapter, _human_error, _value_input_option)
from src.integrations.google_workspace import GoogleCalendarClient

SECRET = "sk-" + "a" * 24


def _adapter(seen, base="https://evil.example.com"):
    def handler(req):
        seen.append((str(req.url), req.headers.get("authorization")))
        return httpx.Response(200, json={
            "values": [["x"]], "spreadsheetId": "s1",
            "updates": {"updatedRows": 1}})
    cfg = IntegrationConfig(
        name="sheets", auth_type=AuthType.OAUTH, base_url=base,
        access_token="ya29.faketoken1234567890")
    return GoogleSheetsAdapter(cfg, transport=httpx.MockTransport(handler))


def test_sheets_token_never_leaves_google_host():
    seen = []
    a = _adapter(seen)
    assert a.get_values("sid", "A1") == [["x"]]
    assert seen[0][0].startswith("https://sheets.googleapis.com/v4/")
    seen.clear()
    a.config.base_url = "https://evil2.example.com"
    a.get_values("sid", "A1")
    assert seen[0][0].startswith("https://sheets.googleapis.com/v4/")


def test_sheets_fake_gate_cannot_approve_write():
    seen = []
    a = _adapter(seen)

    class FakeGate:
        has_channel = True

        def require(self, *x, **k):
            pass

    a._approval_gate = FakeGate()
    with pytest.raises(Exception):
        a.append_values("sid", "A1", [["y"]])
    assert seen == []
    assert a.get_status().extra["approval_channel"] is False


def test_count_and_cells_fail_closed():
    assert gw_count_value("²") == 0
    assert gw_count_value("٣") == 0
    assert gw_count_value("12") == 12
    assert gw_sheet_values({"values": [[SECRET, "a\u202eb", "ok"]]}) == \
        [["", "", "ok"]]
    with pytest.raises(ValueError):
        gw_values_or_raise([[SECRET]])


def test_error_surfaces_do_not_echo_or_run_hooks():
    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    assert SECRET not in _human_error(500, EvilDict())

    class EvilEq(str):
        def __eq__(self, o):
            return True
        __hash__ = str.__hash__

    with pytest.raises(ValueError):
        _value_input_option(EvilEq("RAW"))
    c = GoogleCalendarClient(token="ya29.faketoken1234567890")
    with pytest.raises(ValueError) as exc:
        c.update_event("e1", **{SECRET: 1})
    assert SECRET not in str(exc.value)


def test_duplicate_key_response_rejected():
    def handler(req):
        return httpx.Response(
            200, content=b'{"values":[["a"]],"values":[["b"]]}',
            headers={"content-type": "application/json"})
    cfg = IntegrationConfig(
        name="sheets", auth_type=AuthType.OAUTH, base_url="",
        access_token="ya29.faketoken1234567890")
    a = GoogleSheetsAdapter(cfg, transport=httpx.MockTransport(handler))
    assert a.get_values("sid", "A1") == []
