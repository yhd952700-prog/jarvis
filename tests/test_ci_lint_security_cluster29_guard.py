"""Every compose service drops all capabilities, adds back only its own.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, logs,
process count, memory and CPU bounded, restart policy, healthchecks,
read-only bind mounts, init as PID 1, no-new-privileges, a bounded
noexec ``/tmp`` and a sixty-second stop grace period were pinned on
every service in earlier batches. But ``cap_drop`` was only ever set
on the three repo-built app containers (cluster19): the other 32
services -- postgres, redis, etcd, qdrant, the whole observability
stack, nginx -- still run with Docker's default capability set
(CHOWN, DAC_OVERRIDE, SETUID, SETGID, NET_RAW, MKNOD, ...), so a
compromised data or monitoring container keeps exactly the
privileges the app containers were stripped of. Drop ALL on every
service. The only services that legitimately need any capability
back are the ones whose entrypoint starts as root, fixes ownership
and drops to a service user (postgres, redis: CHOWN/SETUID/SETGID)
and nginx (same, plus NET_BIND_SERVICE for port 80); every other
image runs its process directly and needs none. cap_add beyond that
reviewed per-family set is a regression, not a fix.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENTRYPOINT_DROP_CAPS = {"CHOWN", "SETGID", "SETUID"}
EXPECTED_CAP_ADD = {
    "postgres": ENTRYPOINT_DROP_CAPS,
    "redis": ENTRYPOINT_DROP_CAPS,
    "nginx": ENTRYPOINT_DROP_CAPS | {"NET_BIND_SERVICE"},
}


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


def _list_items(block, key):
    items, active = [], False
    for line in block:
        if re.match(rf"^    {key}:\s*$", line):
            active = True
            continue
        if active:
            match = re.match(r"^\s*-\s*(\S+)\s*$", line)
            if match:
                items.append(match.group(1).strip("'\""))
            elif line.strip() and not line.lstrip().startswith("#"):
                active = False
    return items


def _image_family(block):
    for line in block:
        match = re.match(r"^    image:\s*(\S+)", line)
        if match:
            image = match.group(1)
            for family in EXPECTED_CAP_ADD:
                if family in image:
                    return family
            return None
    return None


def test_every_compose_service_drops_all_capabilities():
    bad, services, with_cap_add = [], 0, 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{compose.relative_to(ROOT)}: {name}"
            if _list_items(block, "cap_drop") != ["ALL"]:
                bad.append(f"{where} cap_drop is not [ALL]")
            expected = EXPECTED_CAP_ADD.get(_image_family(block), set())
            found = set(_list_items(block, "cap_add"))
            if found:
                with_cap_add += 1
            if found != expected:
                bad.append(
                    f"{where} cap_add is {sorted(found)}, "
                    f"must be {sorted(expected)}"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
    assert with_cap_add >= 14, (
        f"only {with_cap_add} services add caps back; "
        "postgres/redis/nginx entrypoints need theirs"
    )
