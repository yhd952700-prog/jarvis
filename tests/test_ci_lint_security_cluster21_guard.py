"""Every compose service bounds its process/thread count.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities and every service bounded its
container logs in earlier batches, but no compose service anywhere
set a pids bound -- a fork bomb (or a runaway subprocess spawner)
in any one container can exhaust the host PID space and take the
gateway and every sibling service down with it. Every service in
every compose file must carry a bounded ``deploy.resources.limits.pids``
(the single authority: top-level ``pids_limit`` beside a deploy
limits block is rejected by current compose-go, cluster46; threads count
against the cgroup pids controller too, so the bound stays generous:
1024, far above postgres max_connections=100 or any Go service's
thread pool, far below host exhaustion).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAX_PIDS = 1024


def _compose_files():
    return sorted(ROOT.rglob("docker-compose*.yml"))


def _services(lines):
    """Yield (service name, block lines) per service in one compose file."""
    name, block, in_services = None, [], False
    for line in lines + [""]:
        if re.match(r"^services:\s*$", line):
            in_services = True
            continue
        if in_services and line and not line[0].isspace():
            in_services = False
        match = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line) if in_services else None
        if match or not in_services:
            if name is not None:
                yield name, block
            name, block = (match.group(1) if match else None), []
            continue
        if name is not None:
            block.append(line)


def test_every_compose_service_bounds_pids():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            found = [
                int(m.group(1))
                for line in block
                if (m := re.match(r"^          pids:\s*(\d+)\s*$", line))
            ]
            if not found:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} missing deploy limits pids"
                )
            elif not 1 <= found[0] <= MAX_PIDS:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"pids {found[0]} outside 1..{MAX_PIDS}"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} compose services; stack deleted?"


def test_no_compose_service_disables_pids_limit():
    bad = []
    for compose in _compose_files():
        for line in compose.read_text().splitlines():
            if re.match(r"^\s*(pids_limit|pids):\s*(-1|0)\s*$", line):
                bad.append(f"{compose.relative_to(ROOT)}: {line.strip()}")
    assert not bad, "\n".join(bad)
