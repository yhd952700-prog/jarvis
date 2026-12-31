"""orphan cluster43 guard: real shutil.disk_usage must be judged.

shutil.disk_usage returns the namedtuple subclass ``shutil.usage``,
never a bare tuple.  ``judged_disk_usage`` required ``type is tuple``
plus ``_fields``, a combination no real value satisfies, so every
production caller (system_health, health, status, cli health)
reported disk (-1.0, -1.0) forever and CI tests
test_v10_health_botmodel + test_health_check_d went red.
"""
import shutil
from collections import namedtuple
from pathlib import Path

from src.common.health_value import judged_disk_usage

ROOT = Path(__file__).resolve().parents[1]


def test_real_disk_usage_is_judged_not_unavailable():
    usage = shutil.disk_usage(str(ROOT))
    percent, free_gb = judged_disk_usage(usage)
    assert percent != -1.0 and free_gb >= 0
    assert abs(percent - round(100.0 * usage.used / usage.total, 1)) < 0.11
    assert abs(free_gb - round(usage.free / (1024 ** 3), 2)) < 0.011


def test_namedtuple_and_evil_subclass_slots_only():
    usage_type = namedtuple("usage", "total used free")
    assert judged_disk_usage(
        usage_type(200 * 1024 ** 3, 50 * 1024 ** 3,
                   150 * 1024 ** 3)) == (25.0, 150.0)

    class Evil(tuple):
        _fields = ("total", "used", "free")

        def __getitem__(self, index):
            raise AssertionError("hook must not run")

    assert judged_disk_usage(Evil((200, 50, 150))) == (25.0, 0.0)
    # Garbage shapes still fail closed, never fabricate.
    assert judged_disk_usage(usage_type(0, 0, 0)) == (-1.0, -1.0)
    assert judged_disk_usage((200, 50, 150)) == (-1.0, -1.0)
    assert judged_disk_usage(None) == (-1.0, -1.0)
    assert judged_disk_usage(usage_type(100, 90, 50)) == (-1.0, -1.0)


def test_all_disk_callers_route_through_judgement():
    for rel in ("src/gateway/system_health.py", "src/gateway/health.py",
                "src/gateway/status.py", "src/cli/health_commands.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "judged_disk_usage(usage)" in text, rel
