"""Every compose service bounds open files and disables core dumps.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, logs,
process count, memory and CPU bounded, restart policy, healthchecks,
read-only bind mounts, init as PID 1, no-new-privileges, a bounded
noexec ``/tmp``, a sixty-second stop grace period and dropping all
capabilities were pinned on every service in earlier batches. But no
service anywhere set ``ulimits``: the process count is capped at
1024, yet each of those processes inherits Docker's default open-file
limit (commonly over a million), so one chatty or compromised
service can exhaust the host file table and starve the gateway and
every sibling; and a crashing process can dump a core file the size
of its memory -- secrets included -- into its writable volume. Pin
``nofile`` soft 4096 / hard 8192 (far above postgres' 100 default
connections, nginx's 1024 worker connections and this stack's real
client counts, far below host exhaustion) and ``core: 0`` on every
service.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED = [
    "    ulimits:",
    "      nofile:",
    "        soft: 4096",
    "        hard: 8192",
    "      core: 0",
]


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


def test_every_compose_service_bounds_ulimits():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{compose.relative_to(ROOT)}: {name}"
            found = [
                line for line in block
                if re.match(r"^    ulimits:", line)
                or re.match(r"^      (nofile|core):", line)
                or re.match(r"^        (soft|hard):", line)
            ]
            if found != EXPECTED:
                bad.append(f"{where} ulimits is {found}, must be {EXPECTED}")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
