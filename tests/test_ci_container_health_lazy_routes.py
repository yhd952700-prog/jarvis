"""CI container/console health: cold-start lazy routes must stay enabled.

Root: gateway registers 138 routers synchronously before bind (measured
import wall 235s), so Build Verification 180s unhealthy and Console
Readability curl exit 7. JARVIS_LAZY_ROUTES=1 registers health first.
Removing either enablement re-reddens both jobs; timeouts must not be
inflated instead.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_verify_image_build_enables_lazy_routes():
    s = (ROOT / "scripts/verify_image_build.py").read_text()
    assert '"JARVIS_LAZY_ROUTES=1"' in s
    assert "default 180" in s  # health window not inflated


def test_console_readability_enables_lazy_routes():
    s = (ROOT / ".github/workflows/ci.yml").read_text()
    job = s.split("console-readability:", 1)[1].split("\n  frontend-gates:", 1)[0]
    assert 'JARVIS_LAZY_ROUTES: "1"' in job
    # a34: ci51 widened the wait 90 -> 300 (health first, routes
    # backfill in background; business probe needs routes ready),
    # guard still pinned 90. Pin the registered 300 exactly.
    assert "seq 1 300" in job
    assert "seq 1 90" not in job
