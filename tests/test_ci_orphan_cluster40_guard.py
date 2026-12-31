"""ci-orphan-cluster40 guard: JSON null tail is not a secret.

The vault-scrubbed MCP result ``{"text": "••••••••",
"vault_ref": null}`` was dropped whole by rpc_result_text:
mcp_secret_text's adjacent-token window ``null}`` judged
secret-shaped via the leet-reserved identity check (exact
``null`` was exempt, ``null}`` was not), so bridge/gateway
write calls returned no content (4 FAILED in CI 52920303145:
vault_mcp_router bridge+write, vault_write_order x2).
"""
from src.common.mcp_value import mcp_secret_text
from src.common.rpc_value import rpc_result_text
from src.common.session_value import secret_shaped_text

SCRUBBED = '{"text": "••••••••", "vault_ref": null}'


def test_scrubbed_json_result_keeps():
    class Item:
        text = SCRUBBED

    class Result:
        content = [Item()]
        is_error = False
        structured_content = None

    assert mcp_secret_text(SCRUBBED) is False
    assert rpc_result_text(Result(), "probe") == SCRUBBED
    for tail in ('null}', '"null"}', "none]", "undefined}"):
        assert secret_shaped_text(tail) is False


def test_leet_reserved_and_split_secret_still_refused():
    for bad in ("nu11", "nu11}", "gl0bal_legacy",
                "account:alice", "sk- " + "a" * 32):
        assert secret_shaped_text(bad) is True
        assert mcp_secret_text(bad) is True
