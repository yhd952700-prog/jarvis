"""API196 首批迁移钉（2026-12-31）：缺席面残留引用迁 canonical。

台账 docs/API196-CLEANUP-LEDGER-20261231.md：存活 12 条全 canonical，
首批清理 a3s 内部文案指向已删面的两处残留引用。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_auto_rollback_trigger_points_at_canonical_upgrade_surface():
    from src.gateway.a3s import AUTO_ROLLBACK_GAP, auto_rollback_status

    assert auto_rollback_status()["trigger"] == "POST /v1/upgrade/rollback"
    assert "/v1/a3s/upgrade/auto-rollback" not in AUTO_ROLLBACK_GAP["gap"]
    assert "POST /v1/upgrade/rollback" in AUTO_ROLLBACK_GAP["gap"]


def test_no_deleted_a3s_surface_refs_in_a3s_source():
    src = (ROOT / "src/gateway/a3s.py").read_text(encoding="utf-8")
    assert "/v1/a3s/upgrade/auto-rollback" not in src
    assert "/v1/a3s/models/custom/backup-view" not in src


def test_canonical_rollback_surface_registered_in_openapi():
    text = (ROOT / "openapi.yaml").read_text(encoding="utf-8")
    assert "\n  /v1/upgrade/rollback:\n" in text
    assert "/v1/a3s/upgrade/auto-rollback" not in text
