"""Every compose service must bound swap to its memory limit.

The hardening series bound ports to loopback, removed known
credential defaults, closed Prometheus admin endpoints, pinned image
digests, capped logs, process count, memory and CPU, set restart
policy, healthchecks, read-only bind mounts, init as PID 1,
no-new-privileges, a bounded noexec ``/tmp``, a sixty-second stop
grace period, dropped all capabilities, capped open files, disabled
core dumps, moved secrets out of the container command and made
postgres/redis/grafana/qdrant/prod master keys fail closed. But the
memory limit alone does not bound total memory: Docker's default
``memswap_limit`` is twice the memory limit, so every service may
also consume up to a full second copy of its limit in swap. One
leaking or compromised service can therefore thrash host swap --
dragging the gateway and every sibling with it -- long before its
memory limit kills it. Pin ``memswap_limit`` exactly equal to each
service's memory limit (zero swap beyond RAM): a service that needs
more than its limit dies and restarts under its restart policy
instead of swapping the host to a standstill. On kernels without
swap accounting Docker warns and ignores the limit, so this never
blocks startup there.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _compose_files():
    return sorted(
        list(ROOT.rglob("docker-compose*.yml"))
        + list(ROOT.rglob("docker-compose*.yaml"))
    )


def _services(lines):
    """Yield (service name, block lines) per service in one compose file."""
    name, block, in_services = None, [], False
    for line in lines + [""]:
        if re.match(r"^services:\s*$", line):
            in_services = True
            continue
        if in_services and line and not line[0].isspace():
            in_services = False
        match = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line) \
            if in_services else None
        if match or not in_services:
            if name is not None:
                yield name, block
            name, block = (match.group(1) if match else None), []
            continue
        if name is not None:
            block.append(line)


def _memory_limit(block):
    """The deploy.resources.limits.memory value, not the reservation."""
    section = None
    for line in block:
        match = re.match(r"^        (limits|reservations):\s*$", line)
        if match:
            section = match.group(1)
            continue
        if section == "limits":
            match = re.match(r"^          memory:\s*(\S+)\s*$", line)
            if match:
                return match.group(1)
    return None


def test_every_compose_service_bounds_swap():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{compose.relative_to(ROOT)}: {name}"
            limit = _memory_limit(block)
            if limit is None:
                bad.append(f"{where} has no memory limit to bound swap to")
                continue
            found = [line.strip() for line in block
                     if re.match(r"^    memswap_limit:", line)]
            if found != [f"memswap_limit: {limit}"]:
                bad.append(
                    f"{where} memswap_limit is {found}, "
                    f"must be exactly ['memswap_limit: {limit}']")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
