"""discord-check-b guards: residual shapes fail-closed.

Labelled bank/pin/magic/credit text, space-token/wrapped
second-identity names, sensitive/shadow params/body/extra
keys, wrapped error vocabulary and leading-zero webhook id
rode the Discord face while mascot/report/member faces
already refused them (probe-proven, temp dir only).
"""
import pytest

from src.common.discord_value import (
    discord_body_or_raise, discord_bool_result,
    discord_command_name_or_raise, discord_content_or_raise,
    discord_error_envelope, discord_extra_clean,
    discord_params_or_raise, discord_text_value,
    discord_webhook_name_or_raise, discord_webhook_url_or_raise,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.discord_adapter import (
    DiscordAdapter, DiscordMessage,
)

LABELLED = (
    "my.pin.is.1234", "my/pin/is/1234", "magic_1ink abc123xyz",
    "credit sc0re 750", "credit score750",
    "magic linkabc123xyz", "pin code1234",
    "bank account12345678", "信用分750", "银行卡123456789",
    "magiclinkabc123xyz", "taxid123456789", "sshkeyabc123xyz",
)
NAMES = (
    "teacher account:alice", "lead human密alice", "team nu11",
    "team gl0bal_legacy", "【alice】", "《alice》",
    "alice•bob", "account:alice", "nu11",
)


def _adapter():
    return DiscordAdapter(IntegrationConfig(
        name="discord", base_url="https://discord.com/api/v10",
        auth_type=AuthType.BEARER_TOKEN, api_key="tok123"))


def test_labelled_text_never_rides():
    for bad in LABELLED:
        with pytest.raises(ValueError):
            discord_content_or_raise(bad)
        assert discord_text_value(bad) == ""
    for good in ("token count 5", "bank account explained",
                 "credit score explained", "alice@example.com",
                 "hello world"):
        assert discord_content_or_raise(good) == good
        assert discord_text_value(good) == good
    # Adapter face: labelled content raises, zero API calls.
    a = _adapter()
    cap = {}
    a._api_call = lambda m, p, params=None, json_body=None: \
        cap.update(m=m) or {}
    with pytest.raises(Exception):
        DiscordAdapter.send_message.__wrapped__(
            a, DiscordMessage(channel_id="123",
                              content="credit score750"))
    assert cap == {}


def test_name_second_identity_refused():
    for bad in NAMES:
        with pytest.raises(ValueError):
            discord_webhook_name_or_raise(bad)
    for good in ("ops", "Ops Alerts", "Alice Smith", "café",
                 "alice@example.com"):
        assert discord_webhook_name_or_raise(good)
    with pytest.raises(ValueError):
        discord_command_name_or_raise("nu11")
    with pytest.raises(ValueError):
        discord_command_name_or_raise("gl0bal_legacy")
    assert discord_command_name_or_raise("ping") == "ping"
    # Read face: second-identity username/guild name reads
    # blank, bare names keep.
    a = _adapter()
    a._api_call = lambda m, p, params=None, json_body=None: {
        "id": "999", "name": "team nu11", "owner_id": "1"}
    assert a.get_guild("999").name == ""
    a._api_call = lambda m, p, params=None, json_body=None: {
        "id": "999", "name": "Alice Smith", "owner_id": "1"}
    assert a.get_guild("999").name == "Alice Smith"


def test_sensitive_shadow_keys_params_body_extra():
    for bad in ({"bank_account": "123"}, {"pin_code": "1234"},
                {"magic_link": "x"}, {"credit_score": 750},
                {"ssh_key": "x"},
                {"author": "alice", "4uthor": "x"},
                {"4uthor": "x", "author": "alice"}):
        with pytest.raises(ValueError):
            discord_params_or_raise(bad)
        with pytest.raises(ValueError):
            discord_body_or_raise(bad)
    for bad in ({"nested": {"ssh_key": "x"}},
                {"account:author": "x"},
                {"【author】": "x", "author": "alice"},
                {"note": "credit score750"}):
        with pytest.raises(ValueError):
            discord_body_or_raise(bad)
    assert discord_params_or_raise(
        {"author": "alice", "token_count": 5,
         "country_code": "HK"}) == {
        "author": "alice", "token_count": 5, "country_code": "HK"}
    assert discord_body_or_raise({"author": "alice"}) == \
        {"author": "alice"}
    # Extra read face: sensitive/shadow/labelled drop, clean
    # facts keep; shadow of the dropped author key drops too.
    cleaned = discord_extra_clean({
        "id": "1", "name": "x", "bank_account": "123",
        "credit_score": 750, "4uthor": "x",
        "note": "credit score750", "token_count": 5})
    assert cleaned == {"id": "1", "name": "x", "token_count": 5}


def test_error_vocabulary_and_webhook_id():
    for bad in ({"ok": "false"}, {"ok": "【false】"},
                {"ok": "f4lse"}, {"success": "false"},
                {"code": "50035", "message": "bad"},
                {"【code】": 50035, "message": "bad"},
                {"code": 50035, "【message】": "bad"}):
        assert discord_error_envelope(bad) is True
    assert discord_error_envelope({"code": 0, "message": "ok"}) \
        is False
    assert discord_error_envelope({"id": "1", "content": "hi"}) \
        is False
    for bad in ("【false】", "f4lse", "false.", " FALSE "):
        assert discord_bool_result(bad) is False
    assert discord_bool_result(True) is True
    with pytest.raises(ValueError):
        discord_webhook_url_or_raise(
            "https://discord.com/api/webhooks/"
            "0123456789012345678/abcDEF123_-xyz")
    assert discord_webhook_url_or_raise(
        "https://discord.com/api/webhooks/"
        "123456789012345678/abcDEF123_-xyz")
