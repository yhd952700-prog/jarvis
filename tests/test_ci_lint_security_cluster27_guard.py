"""Every compose service blocks privilege regain and exec scratch.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, every service bounded its logs,
process count, memory and CPU, restarts unless stopped, declares a
healthcheck, mounts host paths read-only and runs an init as PID 1
in earlier batches. But only the three repo-built app services set
``security_opt: no-new-privileges:true`` -- the other 32 services
(postgres, redis, etcd, qdrant, the whole observability stack) let a
process that stepped down to its service user regain root inside the
container through any setuid binary shipped in the image, and no
service anywhere bounded ``/tmp``: it stays a writable, executable,
unbounded scratch dir where a compromised or buggy service can drop
and run a payload and fill the container filesystem. Pin
``no-new-privileges:true`` on every service and mount ``/tmp`` as a
bounded tmpfs with ``noexec,nosuid,nodev``; data volumes stay
writable, so normal service behaviour is unchanged.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TMPFS = "/tmp:rw,noexec,nosuid,nodev,size=128m"
# Extra bounded tmpfs mounts entrypoints need under read_only root
# filesystems (cluster35); registered exactly, any other extra mount
# or an unhardened form is red.
EXTRA_TMPFS = {
    "/var/run/postgresql:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/var/cache/nginx:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/run:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/var/log/grafana:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/app/logs:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/app/run:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/home/app/.cache:rw,noexec,nosuid,nodev,size=16m,mode=1777",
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
            item = re.match(r"^      - (\S+)\s*$", line)
            if item:
                items.append(item.group(1))
                continue
            if line.strip() and not line.startswith("      "):
                active = False
    return items


def test_every_compose_service_blocks_privilege_regain():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            found = _list_items(block, "security_opt")
            if found != ["no-new-privileges:true"]:
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"security_opt is {found or 'missing'}, "
                    "must be [no-new-privileges:true]"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"


def test_every_compose_service_has_hardened_tmpfs():
    bad, services = [], 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            found = _list_items(block, "tmpfs")
            if not found or found[0] != TMPFS \
                    or not set(found[1:]) <= EXTRA_TMPFS \
                    or len(found) != len(set(found)):
                bad.append(
                    f"{compose.relative_to(ROOT)}: {name} "
                    f"tmpfs is {found or 'missing'}, must be [{TMPFS}]"
                )
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
