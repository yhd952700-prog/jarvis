"""No compose stack may enable the Prometheus admin/lifecycle APIs.

The AUDIT2 guard pinned ``--web.enable-lifecycle`` off in the root
observability stack only.  The verification stack under
infra/observability/ kept both ``--web.enable-lifecycle`` (POST
/-/reload, /-/quit) and ``--web.enable-admin-api`` (delete series,
snapshot, clean tombstones) -- unauthenticated destructive endpoints
reachable by anything that can reach the loopback port (any local
process, any SSRF primitive in the app).  Nothing in the repo calls
those endpoints (the verify script only queries), so the flags are
pure exposure.  Scan every compose file recursively so a third stack
cannot reintroduce them outside the one file the old guard named.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_DANGEROUS = re.compile(r"--web\.enable-(lifecycle|admin-api)\b")


def _compose_files():
    return sorted(ROOT.rglob("docker-compose*.yml"))


def _offenders():
    found = []
    for path in _compose_files():
        rel = path.relative_to(ROOT).as_posix()
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            if _DANGEROUS.search(line):
                found.append((rel, line.strip()))
    return found


def test_no_prometheus_admin_or_lifecycle_api_anywhere():
    assert _offenders() == [], (
        "Prometheus admin/lifecycle APIs are unauthenticated and "
        f"destructive; remove the flag: {_offenders()}"
    )


def test_prometheus_stacks_still_present():
    # Pin the two Prometheus services so the ban above cannot be
    # satisfied by deleting a stack instead of dropping the flags.
    hits = []
    for path in _compose_files():
        rel = path.relative_to(ROOT).as_posix()
        for line in path.read_text(encoding="utf-8").splitlines():
            if "image: prom/prometheus:" in line:
                hits.append(rel)
    assert hits == [
        "docker-compose.observability.yml",
        "infra/observability/docker-compose.yml",
    ]
