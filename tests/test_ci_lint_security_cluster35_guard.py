"""Compose root filesystems must be read-only outside registered app services.

The hardening series bound ports to loopback, removed known
credential defaults, closed Prometheus admin endpoints, pinned image
digests, capped logs, process count, memory, CPU and swap, set
restart policy, healthchecks, read-only bind mounts, init as PID 1,
no-new-privileges, a bounded noexec ``/tmp``, a sixty-second stop
grace period, dropped all capabilities, capped open files, disabled
core dumps, moved secrets out of the container command and made
postgres/redis/grafana/qdrant/prod master keys fail closed. But every
service root filesystem stayed writable: a compromised or buggy
process could drop payloads anywhere in the image, rewrite binaries
or config for the next restart, and fill the container layer --
while every legitimate write already goes to a named volume or the
bounded ``/tmp`` tmpfs. Pin ``read_only: true`` on every service
whose writes are volume/tmpfs-only, with the extra bounded tmpfs
mounts their entrypoints need (postgres socket dir, nginx cache/run,
grafana log dir). The three repo-built app services are the sole
registered exception: the gateway writes ``/app/logs`` and the plugin
registry inside ``/app/plugins`` (source tree, cannot be shadowed by
tmpfs), so they stay writable until those paths move to the data
volume; the exception set is pinned exactly and an expired exception
(app service gaining read_only, or a new writable service) is red.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# (compose path, service) -> why the root filesystem must stay writable.
WRITABLE_EXCEPTIONS = {
    ("docker-compose.yml", "app"),
    ("docker-compose.prod.yml", "api"),
    ("infra/staging/docker-compose.yml", "api"),
}

# image prefix -> extra tmpfs mounts the entrypoint needs under read_only.
EXTRA_TMPFS = {
    "postgres:": ["/var/run/postgresql:rw,noexec,nosuid,nodev,size=16m,mode=1777"],
    "nginx:": [
        "/var/cache/nginx:rw,noexec,nosuid,nodev,size=16m,mode=1777",
        "/run:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    ],
    "grafana/grafana:": ["/var/log/grafana:rw,noexec,nosuid,nodev,size=16m,mode=1777"],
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


def test_compose_root_filesystems_read_only():
    bad, services, seen_exceptions = [], 0, set()
    for compose in _compose_files():
        rel = str(compose.relative_to(ROOT))
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{rel}: {name}"
            found = [line.strip() for line in block
                     if re.match(r"^    read_only:", line)]
            if (rel, name) in WRITABLE_EXCEPTIONS:
                seen_exceptions.add((rel, name))
                if found:
                    bad.append(
                        f"{where} is a registered writable exception but "
                        f"now sets {found}; remove the exception")
                continue
            if found != ["read_only: true"]:
                bad.append(
                    f"{where} read_only is {found}, "
                    "must be exactly ['read_only: true']")
                continue
            image = next((line.split("image:", 1)[1].strip()
                          for line in block
                          if re.match(r"^    image:", line)), "")
            for prefix, mounts in EXTRA_TMPFS.items():
                if image.startswith(prefix):
                    for mount in mounts:
                        if f"- {mount}" not in [line.strip() for line in block]:
                            bad.append(
                                f"{where} ({image}) lacks tmpfs {mount} "
                                "its entrypoint needs under read_only")
    stale = WRITABLE_EXCEPTIONS - seen_exceptions
    if stale:
        bad.append(f"writable exceptions no longer exist: {sorted(stale)}")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
