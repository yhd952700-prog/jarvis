"""admin-check-b guards: NAT64/48 embedded, special ranges, evil keys,
unbounded padding, shadow/split-secret label, load slice, model bounds."""
import ipaddress
import json

import pytest

from src.ai import net_guard as ng
from src.common.admin_value import admin_text_or_none, embedded_ipv4_or_none

ENT = {"host": "api.example.com", "label": "vendor", "reason": "needed"}


def test_nat64_local_use_48_embedded_judged():
    meta = ipaddress.ip_address("64:ff9b:1:a9fe:a9fe:0:808:808")
    loop = ipaddress.ip_address("64:ff9b:1:7f00:1:0:808:808")
    assert embedded_ipv4_or_none(meta) == ipaddress.ip_address("169.254.169.254")
    assert ng.classify_address(meta)[0] == "A"
    assert ng.classify_address(loop)[0] == "A"
    # well-known /96 unchanged
    assert embedded_ipv4_or_none(
        ipaddress.ip_address("64:ff9b::808:808")) == ipaddress.ip_address("8.8.8.8")


def test_special_ipv6_ranges_not_global():
    assert ng.classify_address(ipaddress.ip_address("fec0::1"))[0] == "A"
    assert ng.classify_address(ipaddress.ip_address("2001:20::1"))[0] == "B"
    assert ng.classify_address(ipaddress.ip_address("3fff::1"))[0] == "B"
    assert ng.classify_address(ipaddress.ip_address("2606:4700:4700::1111"))[0] == "C"


def test_evil_key_and_unbounded_padding():
    class Evil(str):
        def __eq__(self, other):
            raise RuntimeError("evil-eq")

        def __hash__(self):
            return hash("host")

    normalized, error = ng.validate_allowlist_entry(
        {Evil("host"): "api.example.com", "label": "x", "reason": "y"})
    assert normalized is None and error
    assert ng.validate_allowlist_entry(
        {**ENT, "host": " " * 5000 + "api.example.com"})[0] is None
    assert ng.validate_allowlist_entry(
        {**ENT, "expires_at": " " * 5000 + "2999-01-01"})[0] is None
    assert ng.validate_allowlist_entry(dict(ENT))[0]["host"] == "api.example.com"


def test_admin_text_canonical_and_separator_secret():
    assert admin_text_or_none("cafe\u0301 label", 200) == "caf\u00e9 label"
    assert admin_text_or_none("a\u00a0b label", 200) == "a b label"
    token = "A" * 24
    assert admin_text_or_none(f"MIT sk-/ {token}", 200) is None
    assert admin_text_or_none(f"sk-. {token}", 200) is None
    assert admin_text_or_none("api.example.com label", 200) is not None


def test_load_expired_prefix_does_not_block_valid(tmp_path):
    entries = [{"host": f"old{i}.example.com", "label": "x", "reason": "y",
                "expires_at": "2020-01-01"} for i in range(50)]
    entries.append({**ENT, "expires_at": None})
    path = tmp_path / "allowlist.json"
    path.write_text(json.dumps({"version": 1, "entries": entries}))
    hosts, valid = ng._load_owner_allowlist_uncached(str(path))
    assert hosts == {"api.example.com"} and len(valid) == 1


def test_admin_endpoint_model_bounds():
    from pydantic import ValidationError

    from src.gateway.net_guard_admin import (
        NetGuardAllowlistEntryIn,
        NetGuardAllowlistReplaceIn,
    )

    with pytest.raises(ValidationError):
        NetGuardAllowlistReplaceIn(entries=[dict(ENT)] * 5000)
    with pytest.raises(ValidationError):
        NetGuardAllowlistEntryIn(host="a.example.com", label="x" * 100000,
                                 reason="y")
    assert NetGuardAllowlistReplaceIn(entries=[dict(ENT)] * 51)
