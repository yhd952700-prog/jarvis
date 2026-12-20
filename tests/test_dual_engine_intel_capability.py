"""Dual-engine intel capability core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.intel_capability import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def _candidate():
    from src.intel.models import Candidate

    return Candidate(
        repo_url="https://github.com/acme/agent", name="agent",
        first_seen_at="t", last_assessed_at="t",
        description="Agent orchestration", topics=["agent", "workflow"])


def test_parse_select_gaps_via_ts_core():
    from src.intel.capabilities import (
        build_gap_records,
        parse_capability_map,
        select_relevant_rows,
    )
    from src.intel.models import GapStatus

    client = _oneshot()
    rows = parse_capability_map(
        "## 1. 感知层\n"
        "| 1.1 | 文本 | 🟢 真接线 | `src/chat.py` |\n"
        "| 2.2 | Agent Runtime | 🔴 假实现 | `src/ai/agent_runtime.py` |\n"
        "| 1.9 | 未知 | 也许有 | - |\n",
        client=client,
    )
    assert len(rows) == 2
    assert rows[0].state is GapStatus.EXISTING
    assert rows[1].state is GapStatus.FAKE
    assert rows[1].file_paths == ("src/ai/agent_runtime.py",)

    relevant = select_relevant_rows(_candidate(), rows, client=client)
    assert [row.row_id for row in relevant] == ["2.2"]

    records = build_gap_records(_candidate(), rows, "t", client=client)
    assert len(records) == 2
    assert records[1].relevant is True
    assert records[0].relevant is False
    assert "唯一对照源：docs/capability-map.md" in records[1].note
    assert "主题匹配：是" in records[1].note


def test_load_missing_map_fails_loudly(tmp_path):
    from src.intel.capabilities import load_capability_map

    with pytest.raises(FileNotFoundError):
        load_capability_map(tmp_path / "missing.md", client=_oneshot())


def test_space_mismatch_refused():
    from src.dual_engine.intel_capability import IntelCapabilityRefusalError
    from src.intel.capabilities import parse_capability_map

    client = _oneshot()
    with pytest.raises(IntelCapabilityRefusalError) as excinfo:
        # Payload claiming another Space than the envelope is refused
        # by the TS core guard.
        client.call(
            "parse", "global_legacy",
            {"text": "", "capability_space_id": "other-space"})
    assert excinfo.value.reason == "space_mismatch"
    assert parse_capability_map("", client=client) == []


def test_unavailable_core_fails_closed():
    from src.dual_engine.intel_capability import IntelCapabilityClient
    from src.intel.capabilities import build_gap_records, parse_capability_map

    def dead_transport(request):
        raise OSError("sidecar down")

    client = IntelCapabilityClient(dead_transport)
    with pytest.raises(Exception):
        parse_capability_map("| 1.1 | x | 🟢 真接线 | src/a.py |", client=client)
    with pytest.raises(Exception):
        build_gap_records(_candidate(), [], "t", client=client)


def test_python_judgement_deleted():
    source = (ROOT / "src/intel/capabilities.py").read_text(encoding="utf-8")
    for marker in ("_STOPWORDS", "_STATE_MAP", "_ENGLISH_TOKEN_RE",
                   "_candidate_tokens", "_row_tokens", "_extract_paths"):
        assert marker not in source
