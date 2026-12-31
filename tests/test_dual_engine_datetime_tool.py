"""Dual-engine 191A: datetime-tool judgement TS sole authority.

The verdicts (operation dispatch order, missing-date
use-now decision, diff/parse required gates and error
selection, diff direction) live only in
sidecar/src/datetime-tool-judgement.ts; DateTimeTool in
src/ai/tools/builtin.py is a thin adapter extracting
typed facts. Operation and date text never cross IPC.
Core unavailable fails closed.
"""
from __future__ import annotations

import pytest


def _datetime_tool():
    """Load builtin.py bypassing src.ai.tools.__init__
    (heavy optional deps); the adapter under test is
    the real DateTimeTool."""
    import importlib.util
    import sys
    import types
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if "src.ai.tools.builtin" not in sys.modules:
        for name, rel in (("src", "src"), ("src.ai", "src/ai"),
                          ("src.ai.tools", "src/ai/tools")):
            if name not in sys.modules:
                pkg = types.ModuleType(name)
                pkg.__path__ = [str(root / rel)]
                sys.modules[name] = pkg
        for mod in ("src.ai.tools.base", "src.ai.tools.builtin"):
            if mod not in sys.modules:
                spec = importlib.util.spec_from_file_location(
                    mod, root / (mod.replace(".", "/") + ".py"))
                module = importlib.util.module_from_spec(spec)
                sys.modules[mod] = module
                spec.loader.exec_module(module)
    return sys.modules["src.ai.tools.builtin"].DateTimeTool()


def test_contract_envelope_and_space_guard():
    from src.dual_engine import datetime_tool_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "datetime_tool_judgement", contract.GLOBAL_SPACE,
        {"phase": "dispatch"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.DatetimeToolContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_datetime_tool_through_ts_core():
    tool = _datetime_tool()
    now = tool._execute("now")
    assert now["operation"] == "now"
    assert set(now) == {"operation", "datetime", "timestamp",
                        "date", "time", "weekday", "timezone"}
    formatted = tool._execute(
        "format", format_str="%Y", date_str="2026-03-04")
    assert formatted == {"operation": "format",
                         "input": "2026-03-04", "formatted": "2026"}
    # Missing date uses now for format/add_days (old contract).
    assert tool._execute("format")["input"] == "now"
    added = tool._execute(
        "add_days", date_str="2026-01-31", days=1)
    assert added["result"] == "2026-02-01"
    assert tool._execute("add_days", days=0)["days_added"] == 0
    diff = tool._execute(
        "diff", date_str="2026-01-01", date_str2="2026-01-03")
    assert diff["days_diff"] == 2
    assert diff["direction"] == "date2 is after date1"
    diff = tool._execute(
        "diff", date_str="2026-01-03", date_str2="2026-01-01")
    assert diff["direction"] == "date2 is before date1"
    diff = tool._execute(
        "diff", date_str="2026-01-01 12:00",
        date_str2="2026-01-01 18:00")
    assert diff["days_diff"] == 0
    assert diff["direction"] == "dates are the same"
    parsed = tool._execute("parse", date_str="2026-02-03")
    assert parsed["year"] == 2026
    assert parsed["month"] == 2
    assert parsed["day"] == 3
    with pytest.raises(
            ValueError,
            match="Both 'date_str' and 'date_str2' are required"):
        tool._execute("diff", date_str="2026-01-01")
    with pytest.raises(
            ValueError, match="'date_str' is required for 'parse'"):
        tool._execute("parse")
    with pytest.raises(ValueError, match="Unknown operation: bogus"):
        tool._execute("bogus")
    with pytest.raises(ValueError, match="Unknown operation: NOW"):
        tool._execute("NOW")


def test_core_unavailable_fails_closed(monkeypatch):
    from src.dual_engine import datetime_tool_judgement as contract

    def boom(*args, **kwargs):
        raise contract.DatetimeToolContractError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.DatetimeToolContractError):
        _datetime_tool()._execute("now")
