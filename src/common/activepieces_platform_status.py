"""Activepieces platform status single exit (逐面换开源自动化面).

选一: Activepieces CE (activepieces/activepieces, MIT core
outside packages/ee + server ee dirs, pinned 0.95.0) as the
n8n alternative (n8n Sustainable Use License restricted,
design only). Whole official usage = official Docker image
ghcr.io/activepieces/activepieces:0.95.0; POC single
container AP_DB_TYPE=PGLITE + AP_REDIS_TYPE=MEMORY +
AP_EDITION=ce on the automation-verify Actions runner
(scripts/activepieces_poc.py). Production route is official
Compose app+worker+Postgres+Redis (>=2 vCPU/4GB).

Boundary (honest, no fake green): shipped workflow authority
stays src/workflow (engine/store/durable); shipped piece
execution stays @activepieces/piece-http 0.13.8 via
connect_apps (src/integrations/activepieces). The CE platform
is a second workflow/automation authority with its own
server/DB/queue; wiring needs an authority ruling first.
This exit only reports status; zero self-built lines deleted.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["activepieces_platform_status"]


def activepieces_platform_status() -> dict[str, Any]:
    # PATH probe only; the platform itself is never executed.
    return path_tool_status(
        'Activepieces CE', 'MIT', ('activepieces',),
        'runs_activepieces_platform',
        'status only; MIT CE whole official image 0.95.0 '
        'evaluated as n8n (restricted licence) alternative, '
        'ee never enabled; heavy Docker platform, Actions POC '
        'only, src/workflow stays shipped workflow authority '
        'and piece-http stays shipped piece execution, '
        'Hughes ruling 2027-01-01 connect entry activepieces-check when used, '
        'zero self-built deleted',
        pinned_version='0.95.0')
