"""Leet reserved placeholders refused on remaining identity faces.

Exact null/none/undefined already refused as member id, channel
credential, bundle member, MCP/RPC server name, pairing/relay
device id, provider type and receipt number, but the leet
respellings (nu11/n0ne/undef1ned) rode as real values beside the
faces cluster4/5 already fixed.  Judgement delegates to the
catalog leet-reserved authority; real values keep.
"""
from src.common.assignment_value import judged_member_id
from src.common.channel_value import credential_or_none
from src.common.diagnostics_value import judged_member_name
from src.common.mcp_value import mcp_name_or_none
from src.common.pairing_value import device_id_or_none
from src.common.provider_value import provider_type_or_none
from src.common.receipt_value import receipt_number_or_empty
from src.common.relay_value import clean_device_id
from src.common.rpc_value import rpc_server_name

LEET = ("nu11", "n0ne", "undef1ned", "gl0bal_legacy", "unassign3d")


def test_leet_reserved_refused_all_faces():
    for bad in LEET:
        assert judged_member_id(bad) == ""
        assert credential_or_none(bad) is None
        assert judged_member_name(bad) is None
        assert judged_member_name(bad + ".txt") is None
        assert mcp_name_or_none(bad) is None
        assert rpc_server_name(bad) is None
        assert device_id_or_none(bad) is None
        assert clean_device_id(bad) is None
        assert provider_type_or_none(bad) is None
        assert receipt_number_or_empty(bad) == ""


def test_real_values_keep():
    assert judged_member_id("alice") == "alice"
    assert credential_or_none("tok_abc123XYZ") == "tok_abc123XYZ"
    assert judged_member_name("docs/guide.txt") == "docs/guide.txt"
    assert mcp_name_or_none("filesystem") == "filesystem"
    assert rpc_server_name("filesystem") == "filesystem"
    assert device_id_or_none("device-42") == "device-42"
    assert clean_device_id("relay-42") == "relay-42"
    assert provider_type_or_none("openai") == "openai"
    assert receipt_number_or_empty("INV-2026-001") == "INV-2026-001"
