"""fix41: frontend-gates job checks twin-tree mirror before building.

af912 rebuilt ui2-clean shipped assets without running
sync-workbench.py, so ui2-workbench kept the previous monaco
generation while CI drift stayed red. The job must run
sync-workbench.py --check before the build steps so a stale
mirror fails fast instead of shipping.
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"


def test_frontend_gates_checks_mirror_before_build():
    text = CI.read_text(encoding="utf-8")
    job = text.index("\n  frontend-gates:")
    check = text.index("sync-workbench.py --check", job)
    build = text.index("npm run build:islands", job)
    assert check < build, (
        "frontend-gates 必须在构建前跑 sync-workbench.py --check，"
        "防 ui2-workbench 镜像漂移出货"
    )
