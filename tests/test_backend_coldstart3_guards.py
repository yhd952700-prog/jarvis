"""Cold-start knife 3 guards (2026-12-29 line3).

Importing src.common.atomic_write (dragged into gateway startup via
src.brand) must not import portalocker at module top: portalocker's
package root pulls portalocker.redis -> redis.asyncio, ~1.3s
cumulative importtime at load ~11, for a lock primitive only used
inside exclusive_file_lock. The lock itself must still really lock.
"""
import subprocess
import sys


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=120)


def test_atomic_write_import_does_not_drag_portalocker_redis():
    proc = _run(
        "import sys\n"
        "import src.common.atomic_write\n"
        "import src.brand\n"
        "for heavy in ('portalocker', 'portalocker.redis', 'redis',\n"
        "              'redis.asyncio'):\n"
        "    assert heavy not in sys.modules, heavy\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_exclusive_file_lock_still_really_locks(tmp_path):
    proc = _run(
        "import sys\n"
        "from src.common.atomic_write import exclusive_file_lock\n"
        f"path = {str(tmp_path / 'x.lock')!r}\n"
        "with exclusive_file_lock(path, timeout=2):\n"
        "    try:\n"
        "        with exclusive_file_lock(path, timeout=0.2):\n"
        "            raise AssertionError('second lock must time out')\n"
        "    except TimeoutError:\n"
        "        pass\n"
        "with exclusive_file_lock(path, timeout=2):\n"
        "    pass\n"
        "assert 'portalocker' in sys.modules\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]
