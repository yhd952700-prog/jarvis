"""orphan cluster14 guard: ops configs must not schedule dead modules.

config/crontab shipped 10 active jobs invoking modules that do not exist
(scripts.backup/cleanup/cost_report/selfcheck, src.memory.consolidate,
src.knowledge.reindex): installing it as documented produced a
ModuleNotFoundError on every run and no backup at all. Active
``python -m <module>`` lines in crontab/supervisor.conf must resolve to a
real file; unwired jobs stay commented with a 未接线 marker.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ["config/crontab", "config/supervisor.conf"]
MODULE_RE = re.compile(r"python3?\s+-m\s+([a-z_][a-z0-9_.]*)")


def _module_exists(module):
    parts = module.split(".")
    return (ROOT.joinpath(*parts).with_suffix(".py").exists()
            or ROOT.joinpath(*parts, "__init__.py").exists())


def test_active_ops_python_modules_exist():
    dead = []
    for name in CONFIGS:
        path = ROOT / name
        if not path.exists():
            continue
        for i, line in enumerate(
                path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith(("#", ";")):
                continue
            for match in MODULE_RE.finditer(line):
                if not _module_exists(match.group(1)):
                    dead.append(f"{name}:{i}:{match.group(1)}")
    assert dead == [], dead


def test_unwired_cron_jobs_stay_commented():
    lines = (ROOT / "config/crontab").read_text(
        encoding="utf-8", errors="ignore").splitlines()
    unwired = set()
    active = set()
    for line in lines:
        stripped = line.strip()
        match = MODULE_RE.search(line)
        if not match:
            continue
        if stripped.startswith("#"):
            unwired.add(match.group(1))
        else:
            active.add(match.group(1))
    assert sorted(unwired & active) == []
