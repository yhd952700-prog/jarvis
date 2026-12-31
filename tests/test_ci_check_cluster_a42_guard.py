"""check a42: remaining permission/restriction flags exact-bool only.

a41 enumerated multiline/allow_newline/allow_secret/... but the
rest of the permissive allow_* family still judged by truthiness
(allow_parent="false" let ../ through, secret_ok=1 let a secret
label through, allow_loopback="false" bound loopback), and the
restrictive flags could be switched off by garbage falsy values
(scan_secrets=0 let a secret params value ride, required=0 let a
blank required label through). Only exact True grants a
permission; only exact False lifts a restriction.
"""
import pathlib
from datetime import datetime, timedelta, timezone

import pytest

from src.common.auth_value import _canonical_label
from src.common.channel_value import telegram_id_or_empty
from src.common.cost_value import cost_label_or_none
from src.common.dropbox_value import dbx_path_or_raise
from src.common.failure_value import failure_params_or_none
from src.common.figma_value import figma_text_or_raise
from src.common.index_value import meta_extra_or_empty
from src.common.mcp_value import mcp_unsafe_text
from src.common.network_value import judged_timestamp
from src.common.notify_value import _identity_or_none
from src.common.pagerduty_value import pagerduty_email_or_raise
from src.common.policy_value import canonical_rel_path
from src.common.provider_value import judged_chat_messages
from src.common.remote_value import lan_host_or_none
from src.common.sanitize_value import judged_text
from src.common.session_value import scope_id_or_none
from src.common.timeout_value import timeout_seconds_clamped

TRUTHY = ["false", "true", 1, [1], {"x": 1}, 1.5, b"x"]
FALSY = [0, "", [], {}, None, 0.0]


def test_garbage_permission_flag_grants_nothing():
    for g in TRUTHY:
        assert telegram_id_or_empty("-123", allow_negative=g) == ""
        assert canonical_rel_path("../etc/passwd",
                                  allow_parent=g) is None
        assert lan_host_or_none("127.0.0.1", allow_loopback=g) is None
        assert lan_host_or_none("0.0.0.0", allow_wildcard=g) is None
        assert judged_text(123, allow_int=g) is None
        assert scope_id_or_none("global_legacy",
                                allow_global_legacy=g) is None
        assert _canonical_label("*", 128, allow_wildcard=g) is None
        assert _identity_or_none("a b", 255, allow_space=g) is None
        assert mcp_unsafe_text("a\ufe0f", allow_variation=g) is True
        assert meta_extra_or_empty({"documents": 5},
                                   allow_documents=g) == {}
        assert timeout_seconds_clamped("5", 60.0, allow_text=g) == 60.0
        future = datetime.now(timezone.utc) + timedelta(days=365)
        assert judged_timestamp(future, allow_future=g) is None
        with pytest.raises(ValueError):
            dbx_path_or_raise("", "x", allow_root=g)
        with pytest.raises(ValueError):
            figma_text_or_raise("password: hunter2example", "x", 255,
                                secret_ok=g)
        assert judged_chat_messages(
            [{"role": "user", "content": [{"type": "text"}]}],
            ["user"], allow_block_content=g) == []


def test_garbage_falsy_does_not_lift_restriction():
    for g in FALSY:
        assert failure_params_or_none(
            {"note": "password: hunter2example"},
            scan_secrets=g) == {}
        assert cost_label_or_none("", 255, required=g) is None
        with pytest.raises(ValueError):
            pagerduty_email_or_raise("", required=g)


def test_exact_bool_still_works_and_census_floor():
    assert telegram_id_or_empty("-123", allow_negative=True) == "-123"
    assert canonical_rel_path("../etc/passwd",
                              allow_parent=True) == "../etc/passwd"
    assert lan_host_or_none("127.0.0.1",
                            allow_loopback=True) == "127.0.0.1"
    assert judged_text(123, allow_int=True) == "123"
    assert scope_id_or_none("global_legacy",
                            allow_global_legacy=True) == "global_legacy"
    assert dbx_path_or_raise("", "x", allow_root=True) == ""
    assert failure_params_or_none(
        {"note": "password: hunter2example"},
        scan_secrets=False) == {"note": "password: hunter2example"}
    assert cost_label_or_none("", 255, required=False) == ""
    assert pagerduty_email_or_raise("", required=False) == ""
    # census floor: exact-bool flag sites must not shrink back
    root = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
    sites = 0
    for name in ("admin_value.py", "auth_value.py", "channel_value.py",
                 "cost_value.py", "dropbox_value.py", "expiry_value.py",
                 "failure_value.py", "figma_value.py", "index_value.py",
                 "mcp_value.py", "network_value.py", "notify_value.py",
                 "pagerduty_value.py", "policy_value.py",
                 "provider_value.py", "remote_value.py",
                 "sanitize_value.py", "session_value.py",
                 "spend_value.py", "timeout_value.py",
                 "voice_shape_value.py"):
        text = (root / name).read_text()
        sites += sum(
            text.count(p) for p in (
                "allow_emoji_vs is True", "allow_wildcard is True",
                "allow_negative is not True", "allow_root is True",
                "secret_ok is not True", "allow_documents is True",
                "allow_variation is True", "allow_future is not True",
                "allow_space is not True", "allow_parent is not True",
                "allow_vault_scheme is True",
                "allow_block_content is True",
                "allow_loopback is True", "allow_int is True",
                "allow_global_legacy is True", "allow_global is True",
                "allow_text is not True", "allow_text is True",
                "allow_nonfinite is not True",
                "scan_secrets is False", "require_tz is not False",
                "required is not False"))
    assert sites >= 24
