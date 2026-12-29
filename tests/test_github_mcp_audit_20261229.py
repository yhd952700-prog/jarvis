"""github-mcp-server audit guard (20261229).

Toolset exposure judgement: read-only mode wins over an
explicitly listed write tool, write tools need approval,
untrusted public content needs lockdown, garbage never
exposes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.mcp_value import (  # noqa: E402
    judged_mcp_tool_exposure, mcp_tool_may_expose)


def test_read_tool_in_enabled_toolset_exposes():
    assert judged_mcp_tool_exposure(
        "issues", True, True, False, False, False) == "expose_read"
    assert mcp_tool_may_expose(
        "issues", True, True, False, False, False)


def test_read_only_mode_wins_over_explicit_write_tool():
    assert judged_mcp_tool_exposure(
        "repos", True, False, True, True, False) == \
        "refuse_read_only_write"
    assert not mcp_tool_may_expose(
        "repos", True, False, True, True, False)


def test_write_tool_needs_approval():
    assert judged_mcp_tool_exposure(
        "pull_requests", True, False, False, False, False) == \
        "refuse_write_no_approval"
    assert judged_mcp_tool_exposure(
        "pull_requests", True, False, False, True, False) == \
        "expose_write_approved"


def test_disabled_toolset_and_lockdown():
    assert judged_mcp_tool_exposure(
        "actions", False, True, False, False, False) == \
        "refuse_toolset_disabled"
    assert judged_mcp_tool_exposure(
        "issues", True, True, False, False, True) == \
        "expose_read_lockdown"


def test_garbage_never_exposes():
    for bad in [("", True, True, False, False, False),
                ("issues", "yes", True, False, False, False),
                ("issues", True, "false", False, False, False),
                (None, True, True, False, False, False)]:
        assert judged_mcp_tool_exposure(*bad) is None
        assert not mcp_tool_may_expose(*bad)
