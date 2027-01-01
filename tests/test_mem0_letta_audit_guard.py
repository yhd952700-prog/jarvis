"""Mem0/Letta audit guard: verdicts registered, no silent adoption.

Enabling Mem0 by default, re-enabling its telemetry, or adopting
Letta (dependency or copied code) must first update
docs/MEM0-LETTA-AUDIT-20261226.md in the same batch; this guard
fails if those invariants move while the register still says no.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "MEM0-LETTA-AUDIT-20261226.md"
MEMORY = ROOT / "src" / "knowledge" / "memory.py"


def test_mem0_letta_register_present_with_verdicts():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "Mem0",
        "Letta",
        "Apache-2.0",
        "already in Jarvis, default off",
        "derived_replica",
        "never whole harness",
        "Zero new dependencies",
    ):
        assert needle in text, needle


def test_no_letta_dependency_silently_added():
    for name in ("pyproject.toml", "requirements.txt", "uv.lock"):
        path = ROOT / name
        if not path.exists():
            continue
        lowered = path.read_text(encoding="utf-8", errors="ignore").lower()
        assert "letta" not in lowered, name


def test_mem0_auto_when_configured_and_telemetry_hard_disabled():
    text = MEMORY.read_text(encoding="utf-8")
    assert "use_mem0: bool | None = None" in text  # 面2配置齐自动开
    assert "_disable_mem0_telemetry" in text
