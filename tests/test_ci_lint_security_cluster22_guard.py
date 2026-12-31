"""Every compose service bounds its memory and CPU.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, every service bounded its
container logs and its process count in earlier batches, and 18
services already carried ``deploy.resources.limits`` -- but the other
17 (the whole observability stack, prod nginx/postgres/redis, the
main app/postgres) had no memory or CPU bound at all, so one leaking
or compromised container can OOM the host and take the gateway and
every sibling service down with it. Every service in every compose
file must carry bounded memory and cpus limits, in the same shape the
already-limited services use.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAX_MEMORY_BYTES = 8 * 1024**3
MAX_CPUS = 4.0
_UNITS = {"B": 1, "K": 1024, "M": 1024**2, "G": 1024**3}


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


def _limits(block):
    """Return (memory, cpus) strings from deploy.resources.limits."""
    memory = cpus = None
    in_limits = False
    for line in block:
        if re.match(r"^\s+limits:\s*$", line):
            in_limits = True
            continue
        if in_limits and re.match(r"^\s+reservations:\s*$", line):
            in_limits = False
        if not in_limits:
            continue
        match = re.match(r"^\s+memory:\s*'?\"?([0-9.]+[BKMG]?)", line)
        if match:
            memory = match.group(1)
        match = re.match(r"^\s+cpus:\s*'?\"?([0-9.]+)", line)
        if match:
            cpus = match.group(1)
    return memory, cpus


def _memory_bytes(value):
    match = re.fullmatch(r"([0-9.]+)([BKMG]?)", value)
    if not match:
        return None
    return float(match.group(1)) * _UNITS[match.group(2) or "B"]


def test_every_compose_service_bounds_memory_and_cpus():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            memory, cpus = _limits(block)
            where = f"{compose.relative_to(ROOT)}: {name}"
            if memory is None or cpus is None:
                bad.append(f"{where} missing deploy.resources.limits")
                continue
            size = _memory_bytes(memory)
            if size is None or not 0 < size <= MAX_MEMORY_BYTES:
                bad.append(f"{where} memory limit {memory} unbounded")
            if not 0 < float(cpus) <= MAX_CPUS:
                bad.append(f"{where} cpus limit {cpus} unbounded")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} compose services; stack deleted?"


def test_no_compose_service_disables_resource_limits():
    bad = []
    for compose in _compose_files():
        for line in compose.read_text().splitlines():
            if re.match(r"^\s+(memory|cpus):\s*'?\"?(0|0\.0+)(['\"\s]|$)", line):
                bad.append(f"{compose.relative_to(ROOT)}: {line.strip()}")
    assert not bad, "\n".join(bad)
