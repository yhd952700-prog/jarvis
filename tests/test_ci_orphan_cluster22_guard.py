"""Guard: runtime ledger state must not live tracked at repo root.

The four ledgers resolve through workspace_store_path (data dir /
env override); copies at the repo root are stray runtime snapshots
with wall-clock timestamps, not inputs. Pin: absent + gitignored,
while the owning modules still resolve the same filenames.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEDGERS = {
    ".radar-signals.json": "src/ai/opportunity_radar.py",
    ".external-requests.json": "src/ai/external_requests.py",
    ".contract-expiry.json": "src/ai/contract_expiry.py",
    ".redteam-status.json": "src/security/redteam_selfcheck.py",
}


def test_runtime_ledgers_not_tracked_at_root():
    present = [name for name in LEDGERS if (ROOT / name).exists()]
    assert not present, f"runtime state tracked at repo root: {present}"


def test_runtime_ledgers_gitignored_and_still_resolved():
    ignore_lines = {
        line.strip()
        for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    }
    for name, owner in LEDGERS.items():
        assert f"/{name}" in ignore_lines, f"{name} missing from .gitignore"
        source = (ROOT / owner).read_text(encoding="utf-8")
        assert "workspace_store_path" in source, owner
        assert name.lstrip(".") in source, owner
