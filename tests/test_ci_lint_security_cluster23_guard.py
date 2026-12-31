"""Every compose service restarts unless explicitly stopped.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, and every service bounded its
logs, process count, memory and CPU in earlier batches -- and the
prod/observability/main stacks all carry ``restart: unless-stopped``.
But the 16 infra data services (the root infra stack plus the etcd,
postgres, qdrant and redis sub-stacks) had no restart policy at all:
a docker daemon restart or host reboot leaves the data services down
while the app stack, which does restart, comes back and fails against
dead databases. Every service in every compose file must declare a
restart policy that survives a daemon restart, and a depends_on on a
service that has a healthcheck must wait for service_healthy.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
ALLOWED_RESTART = {"unless-stopped", "always"}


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


def _restart(block):
    for line in block:
        match = re.match(r"^    restart:\s*'?\"?([A-Za-z-]+)", line)
        if match:
            return match.group(1)
    return None


def _depends(block):
    """Return {target: condition or None} from a depends_on block."""
    deps, in_deps, target = {}, False, None
    for line in block:
        if re.match(r"^    depends_on:\s*$", line):
            in_deps = True
            continue
        if in_deps and re.match(r"^    \S", line):
            break
        if not in_deps:
            continue
        match = re.match(r"^      -\s*([A-Za-z0-9_.-]+)\s*$", line)
        if match:
            deps[match.group(1)] = None
            continue
        match = re.match(r"^      ([A-Za-z0-9_.-]+):\s*$", line)
        if match:
            target = match.group(1)
            deps[target] = None
            continue
        match = re.match(r"^        condition:\s*([A-Za-z_]+)", line)
        if match and target is not None:
            deps[target] = match.group(1)
    return deps


def test_every_compose_service_restarts_unless_stopped():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            restart = _restart(block)
            if restart not in ALLOWED_RESTART:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"restart={restart!r} does not survive a daemon restart"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} compose services; stack deleted?"


def test_depends_on_healthchecked_service_waits_for_healthy():
    bad = []
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        blocks = dict(_services(lines))
        healthy = {
            name
            for name, block in blocks.items()
            if any(re.match(r"^    healthcheck:\s*$", line) for line in block)
        }
        for name, block in blocks.items():
            for target, condition in _depends(block).items():
                if target in healthy and condition != "service_healthy":
                    bad.append(
                        f"{compose.relative_to(ROOT)}: {name} depends_on "
                        f"{target} (has healthcheck) without service_healthy"
                    )
    assert not bad, "\n".join(bad)
