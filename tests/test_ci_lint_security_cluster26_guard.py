"""Every compose service runs an init as PID 1.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, every service bounded its logs,
process count, memory and CPU, restarts unless stopped, declares a
healthcheck and mounts host paths read-only in earlier batches. But
no compose service anywhere set ``init:`` -- the application process
itself runs as PID 1, where the kernel gives it no default signal
handlers and nobody reaps its orphaned children: ``docker stop``
SIGTERM is silently ignored by processes that never installed a
handler (the container then waits out the full kill timeout), and
every double-forked grandchild that outlives its parent stays a
zombie for the life of the container, eating the pids budget the
earlier batch bounded. ``init: true`` puts Docker's tiny init
(tini) at PID 1 to forward signals and reap zombies; it changes
nothing about the application itself.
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


def test_every_compose_service_runs_init():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            found = [
                m.group(1)
                for line in block
                if (m := re.match(r"^    init:\s*(\S+)\s*$", line))
            ]
            if found != ["true"]:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"init is {found or 'missing'}, must be [true]"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"


def test_no_compose_service_disables_init():
    for compose in _compose_files():
        for line in compose.read_text().splitlines():
            assert not re.match(r"^\s*init:\s*(false|no|off)\s*$", line), (
                f"{compose.relative_to(ROOT)}: init disabled: {line}")
