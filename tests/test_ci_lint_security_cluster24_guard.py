"""Every compose service declares a healthcheck.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, and every service bounded its
logs, process count, memory and CPU and restarts unless stopped in
earlier batches. But 14 of the 35 services had no healthcheck at
all -- the whole observability stack, the prod nginx and the main
app: a hung-but-alive process is never restarted, ``depends_on``
cannot wait for it to be healthy, and ``docker ps`` reports it
indistinguishable from a working service. Every service must declare
a healthcheck with a bounded interval/timeout/retries. The sole
reviewed exception is the OpenTelemetry collector: its image is
scratch-based with no shell or probe binary to exec, so a container
healthcheck cannot run inside it; the exception is pinned here so
it cannot silently grow.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
# (compose path relative to repo root, service) -> why no healthcheck
# can run inside the image. Reviewed exceptions only; a stale entry
# (service gone or healthcheck added) fails the guard below.
NO_HEALTHCHECK_EXCEPTIONS = {
    ("docker-compose.observability.yml", "otel-collector"):
        "scratch image, no shell/probe binary to exec",
}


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


def _healthcheck(block):
    """Return the healthcheck sub-block lines, or None."""
    for index, line in enumerate(block):
        if re.match(r"^    healthcheck:\s*$", line):
            sub = []
            for follow in block[index + 1:]:
                if follow.strip() and not follow.startswith("      "):
                    break
                sub.append(follow)
            return sub
    return None


def test_every_compose_service_has_healthcheck():
    bad, services, seen_exceptions = [], 0, set()
    for compose in _compose_files():
        rel = compose.relative_to(ROOT).as_posix()
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            health = _healthcheck(block)
            if (rel, name) in NO_HEALTHCHECK_EXCEPTIONS:
                seen_exceptions.add((rel, name))
                if health is not None:
                    bad.append(
                        f"{rel}: {name} has a healthcheck; drop the "
                        "stale NO_HEALTHCHECK_EXCEPTIONS entry"
                    )
                continue
            if health is None:
                bad.append(f"{rel}: {name} has no healthcheck")
                continue
            text = "\n".join(health)
            for key in ("test:", "interval:", "timeout:", "retries:"):
                if not re.search(rf"^      {key}", text, re.M):
                    bad.append(f"{rel}: {name} healthcheck lacks {key}")
    stale = set(NO_HEALTHCHECK_EXCEPTIONS) - seen_exceptions
    if stale:
        bad.append(f"stale healthcheck exceptions (service gone): {sorted(stale)}")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} compose services; stack deleted?"


def test_healthcheck_probes_are_bounded():
    """No healthcheck may probe forever: timeout < interval, retries small."""
    bad = []
    for compose in _compose_files():
        rel = compose.relative_to(ROOT).as_posix()
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            health = _healthcheck(block)
            if health is None:
                continue
            text = "\n".join(health)
            interval = re.search(r"^      interval:\s*(\d+)s", text, re.M)
            timeout = re.search(r"^      timeout:\s*(\d+)s", text, re.M)
            retries = re.search(r"^      retries:\s*(\d+)", text, re.M)
            if not (interval and timeout and retries):
                bad.append(f"{rel}: {name} healthcheck timing unparsable")
                continue
            if int(timeout.group(1)) >= int(interval.group(1)):
                bad.append(f"{rel}: {name} healthcheck timeout >= interval")
            if not 1 <= int(retries.group(1)) <= 10:
                bad.append(f"{rel}: {name} healthcheck retries out of 1..10")
    assert not bad, "\n".join(bad)
