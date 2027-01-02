"""Wiring guard: session scale baseline Actions evidence.

database-90ba6bd17436: session_scale_baseline.py (1000 sessions /
500k rows pagination + full-text search) only ran by hand and had
rotted against the current contract (register/login deleted in
legacy12, history check expected turns*2 rows the seed never
wrote). The session-scale-baseline workflow runs it --strict on
Actions; this guard runs everywhere (no gateway) and fails if a
step, trigger path, strict flag, scale, or evidence line is
deleted, so coverage cannot silently stop again. It also pins
the bounded-fetch search fix the baseline exposed (gateway search
must not page through the whole hit set to fill one page).
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "session-scale-baseline.yml"
SCRIPT = ROOT / "scripts" / "acceptance" / "session_scale_baseline.py"

TRIGGER_PATHS = (
    ".github/workflows/session-scale-baseline.yml",
    "scripts/acceptance/session_scale_baseline.py",
    "scripts/acceptance/account_tree_e2e.py",
    "src/gateway/chat.py",
    "src/ai/conversation_store.py",
    "src/common/fulltext_search.py",
    "src/common/search_tokens.py",
    "tests/test_session_scale_baseline_workflow_guard.py",
    "src/common/failure_value.py",
    "src/common/chat_value.py",
    "src/common/pagination.py",
    "src/dual_engine/protocol.py",
    "src/integrations/hermes/session_lifecycle.py",
    "tests/test_session_mount_p95_hardening_guard.py",
    "tests/test_session_cold_warmup_guard.py",
    "src/common/session_value.py",
    "tests/test_session_list_p95_hardening_guard.py",
    "src/dual_engine/contract.py",
    "src/dual_engine/message_pages.py",
    "tests/test_session_search_bounded_fetch.py",
    "tests/test_session_search_scan_p95_hardening_guard.py",
    "tests/test_session_search_deep_offset_merged_guard.py",
    "tests/test_session_search_deep_pagination_p95_guard.py",
    "src/ai/observability.py",
    "src/common/sqlite_no_mmap.py",
    "src/common/expiry.py",
    "src/common/atomic_write.py",
    "src/logging_config.py",
    "pyproject.toml",
    "uv.lock",
)


def test_workflow_runs_full_scale_strict_with_evidence():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    for path in TRIGGER_PATHS:
        assert workflow.count(f'"{path}"') == 2, path
    assert "python scripts/acceptance/session_scale_baseline.py" in workflow
    assert "--sessions 1000 --turns 500 --strict" in workflow
    assert "SESSION_SCALE_EVIDENCE" in workflow
    assert "SESSION_SCALE_REPORT_OK" in workflow
    assert 'ev["dataset"]["rows"] == 500000' in workflow
    assert 'ev["slow_count"] == 0' in workflow
    assert 'ev["check_fail_count"] == 0' in workflow
    # Pinned runtimes, locked deps, least privilege (same as
    # backup-restore-e2e).
    assert 'node-version: "24.24.0"' in workflow
    assert "uv sync --frozen --no-dev --extra tests" in workflow
    assert "permissions:\n  contents: read" in workflow
    assert "persist-credentials: false" in workflow


def test_script_current_contract_no_fake_green():
    script = SCRIPT.read_text(encoding="utf-8")
    # Owner local-session is the only entry; deleted routes pinned.
    assert "/v1/auth/local-session" in script
    assert '"/v1/accounts/register"' in script
    assert '"/v1/auth/login"' in script
    assert "status != 404" in script
    assert "_register_root" not in script
    assert 'seed = _seed(db_path, OWNER' in script
    assert "owner_principal" in script
    # History check matches seeded rows (one row per turn).
    assert "expected_messages = args.turns\n" in script
    assert "turns * 2" not in script
    # Search mode honest: tantivy priority / FTS5 fallback, never
    # degraded-as-pass; cold build disclosed, not hidden.
    assert '"tantivy-bigram", "fts5-bigram"' in script
    assert "search_warmup_ms" in script
    assert "tantivy_build_ms" in script
    assert "_build_tantivy" in script
    assert "SESSION_SCALE_EVIDENCE" in script
    # Strict gate stays a real exit code.
    assert "if args.strict and (report[\"slow_count\"]" in script


def test_gateway_search_bounded_fetch_pinned():
    chat = (ROOT / "src" / "gateway" / "chat.py").read_text(
        encoding="utf-8")
    # Bounded fetch: stop once the page window is filled; the old
    # page-through-100k-hit-set loop must not come back.
    assert "len(kept) < offset + limit" in chat
    assert "database-90ba6bd17436" in chat
    assert "context.is_root is True" in chat
    store = (ROOT / "src" / "ai" / "conversation_store.py").read_text(
        encoding="utf-8")
    assert "_tantivy_len_memo" in store
    assert "session_titles_bulk" in store
    assert "_registered_sessions" in chat
    assert "COUNT(*) OVER()" in store
    script = SCRIPT.read_text(encoding="utf-8")
    assert "PAGE_ROUNDS = 20" in script
    assert "page_size=200" in script
    assert "WITH RECURSIVE ids(x)" in store
    assert "list_warmup_ms" in script
    assert "mount_warmup_ms" in script
