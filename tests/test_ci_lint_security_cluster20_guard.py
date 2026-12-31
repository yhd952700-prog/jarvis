"""Every compose service bounds its container logs.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned and the app
containers dropped all capabilities in earlier batches, but no compose
service anywhere set ``logging:`` -- Docker's default json-file driver
keeps container stdout/stderr forever, so one chatty or compromised
service fills the host disk and takes the gateway (and its data
volume) down with it. Every service in every compose file must use
the shared bounded logging anchor (json-file, 10m x 3 files), defined
once per file, so log growth is capped everywhere by construction.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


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


def test_every_compose_service_bounds_container_logs():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            if not any(
                re.match(r"^\s*logging:\s*\*default-logging\s*$", l) for l in block
            ):
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    "missing logging: *default-logging"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} compose services; stack deleted?"


def test_logging_anchor_is_bounded_in_every_compose_file():
    bad, anchored = [], 0
    for compose in _compose_files():
        text = compose.read_text()
        if not re.search(r"^services:\s*$", text, re.M):
            continue
        anchored += 1
        rel = compose.relative_to(ROOT)
        if not re.search(r"^x-logging:\s*&default-logging\s*$", text, re.M):
            bad.append(f"{rel}: missing x-logging anchor")
            continue
        if not re.search(r'^\s+max-size:\s*"?10m"?\s*$', text, re.M):
            bad.append(f"{rel}: anchor max-size is not 10m")
        if not re.search(r'^\s+max-file:\s*"?3"?\s*$', text, re.M):
            bad.append(f"{rel}: anchor max-file is not 3")
    assert not bad, "\n".join(bad)
    assert anchored >= 10, f"only {anchored} compose files with services"
