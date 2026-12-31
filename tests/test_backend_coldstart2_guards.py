"""Cold-start knife 2 guards (2026-12-29 line3).

Importing the emergency stop (hit on every dual-engine judgement
via ensure_default_supervisor) must not drag the whole automation
package root: audit -> kernels.audit -> reliability.metrics ->
portalocker -> redis was ~19s cumulative importtime at load 20.
Package-root names stay available lazily (PEP 562).
"""
import subprocess
import sys


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=120)


def test_estop_import_does_not_drag_automation_root():
    proc = _run(
        "import sys\n"
        "from src.automation.estop import get_emergency_stop\n"
        "assert get_emergency_stop().active is False\n"
        "for heavy in ('src.automation.audit', 'src.kernels.audit',"
        " 'src.reliability.metrics', 'redis', 'portalocker'):\n"
        "    assert heavy not in sys.modules, heavy\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_package_root_names_still_resolve_lazily():
    proc = _run(
        "from src.automation import EmergencyStop, get_emergency_stop\n"
        "from src.automation.estop import EmergencyStop as Direct\n"
        "assert EmergencyStop is Direct\n"
        "import src.automation as pkg\n"
        "assert 'AutomationAudit' in dir(pkg)\n"
        "try:\n"
        "    pkg.NoSuchName\n"
        "except AttributeError:\n"
        "    pass\n"
        "else:\n"
        "    raise AssertionError('missing attr must raise')\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]
