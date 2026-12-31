"""Legacy three faces src caller guard (2026-12-30, f5e7cddba).
git grep HEAD non-docs: spaces 139, team 133, employees 349 hits.
Live callers remain, no equivalent new face; pin src caller sets so
new legacy callers go red and migration must come first.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
KNOWN = {
    "/v1/spaces": {"src/company_space/roles.py", "src/gateway/company_space_api.py", "src/gateway/spaces.py", "src/observability/api_usage.py", "src/spaces/adapter.py"},
    "/v1/team": {"src/ai/team_service.py", "src/gateway/ai_management.py", "src/gateway/task_ledger.py", "src/gateway/team.py", "src/observability/api_usage.py", "src/team/store.py"},
    "/v1/employees": {"src/desktop/tray_state.py", "src/gateway/ai_management.py", "src/gateway/employees_ext.py", "src/gateway/skills.py", "src/observability/api_usage.py", "src/workbench/identity_mapping.py"},
}

def _callers(face):
    return {p.relative_to(ROOT).as_posix() for p in SRC.rglob("*.py") if face in p.read_text(encoding="utf-8", errors="ignore")}

def test_legacy_src_callers_pinned_no_new():
    assert SRC.is_dir(), "src missing, guard must not fake-green"
    for face, known in KNOWN.items():
        actual = _callers(face)
        assert actual == known, f"{face} drift new={sorted(actual-known)} gone={sorted(known-actual)}"
