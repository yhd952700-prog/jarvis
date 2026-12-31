"""patrol-entry-wiring29: tree-sitter-pod pod-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

POD = (
    "=pod\n\n"
    "=head1 SecretTitleXYZ\n\n"
    "Para B<SecretBoldXYZ> C<SecretCodeXYZ> "
    "L<https://secret.example/x>\n\n"
    "=head2 SecretSectionXYZ\n\n"
    "=over 4\n\n"
    "=item *\n\nFirst\n\n"
    "=item *\n\nSecond\n\n"
    "=back\n\n"
    "=head3 SecretSubXYZ\n\n"
    "=begin html\n\n<p>SecretHtmlXYZ</p>\n\n=end html\n\n"
    "=for comment SecretForXYZ\n\n"
    "=cut\n"
)


def test_pod_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "pod-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "tree-sitter-pod"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "adoc-check" in ids and "rst-check" in ids


def test_pod_check_runs_and_fails_closed():
    out = run_tool("pod-check",
                   TextToolRunRequest(text=POD, options={}))
    result = out["result"]
    assert result["head1_count"] == 1
    assert result["head2_count"] == 1
    assert result["head3plus_count"] == 1
    assert result["item_count"] == 2
    assert result["over_count"] == 1
    assert result["begin_count"] == 1
    assert result["for_count"] == 1
    assert result["link_count"] == 1
    assert result["bold_count"] == 1
    assert result["code_count"] == 1
    assert result["has_pod"] is True
    assert result["has_cut"] is True
    blob = json.dumps(result)
    for secret in ("Secret", "secret.example"):
        assert secret not in blob
    for text in ["", "hello world", "<html></html>"]:
        try:
            run_tool("pod-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("pod-check",
                 TextToolRunRequest(text=POD, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.pod_summary import summarize_pod

    assert summarize_pod(POD + "x" * 1000001) is None
    assert summarize_pod(None) is None
