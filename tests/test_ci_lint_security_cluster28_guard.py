"""Every compose service gets time to shut down cleanly.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, every service bounded its logs,
process count, memory and CPU, restarts unless stopped, declares a
healthcheck, mounts host paths read-only, runs an init as PID 1,
blocks privilege regain and mounts a bounded noexec ``/tmp`` in
earlier batches. But no service anywhere set ``stop_grace_period``,
so every container gets Docker's default ten seconds between the
stop signal and SIGKILL: a postgres checkpoint, a redis RDB save on
shutdown, a Prometheus WAL checkpoint, a loki/tempo flush or the
app draining in-flight requests can all run past ten seconds, and
the process is then killed mid-write -- recovery on next start at
best, a torn data file at worst, on exactly the stateful services
the named volumes exist to protect. Pin a sixty-second grace
period on every service; a service that exits promptly still stops
promptly, only a hung one waits longer before SIGKILL.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
GRACE = "60s"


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


def test_every_compose_service_has_stop_grace_period():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            found = [
                m.group(1)
                for line in block
                for m in [re.match(r"^    stop_grace_period:\s*(\S+)\s*$",
                                   line)]
                if m
            ]
            if found != [GRACE]:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"stop_grace_period is {found or 'missing'}, "
                    f"must be [{GRACE}]"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
