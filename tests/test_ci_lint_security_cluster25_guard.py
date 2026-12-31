"""Every compose bind mount is read-only.

Ports were bound to loopback, known credential defaults removed,
Prometheus admin endpoints closed, images digest-pinned, the app
containers dropped all capabilities, and every service bounded its
logs, process count, memory and CPU, restarts unless stopped and
declares a healthcheck in earlier batches. But 9 of the 26 bind
mounts still mounted host paths read-write -- the whole
observability stack's config files (prometheus/alertmanager/
otel-collector/tempo/loki/promtail configs and the prometheus rules
directory), promtail's log directory and the postgres init SQL: a
buggy or compromised container could rewrite its own configuration
on the host and have the rewrite survive restarts, while sibling
mounts (grafana, nginx, infra observability) were already ``:ro``.
Named volumes stay writable (they are the data); bind mounts of
host files/directories must be ``:ro``. A future genuinely-writable
bind mount must be registered below with its reason, and a stale
registration fails this guard.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
# (compose path relative to repo root, mount source) -> why this host
# path must stay writable from inside the container. Reviewed
# exceptions only; a stale entry fails the guard below.
RW_BIND_EXCEPTIONS = {}


def _compose_files():
    return sorted(
        list(ROOT.rglob("docker-compose*.yml"))
        + list(ROOT.rglob("docker-compose*.yaml"))
    )


def _volume_items(lines):
    """Yield volume list-item texts from service ``volumes:`` blocks."""
    in_volumes = False
    for line in lines:
        if re.match(r"^    volumes:\s*$", line):
            in_volumes = True
            continue
        if in_volumes:
            item = re.match(r"^      - (.+)$", line)
            if item:
                yield item.group(1).strip().strip("\"'")
                continue
            if line.strip() and not line.lstrip().startswith("#") \
                    and not line.startswith("        "):
                in_volumes = False


def _is_bind(item):
    return item.startswith(("./", "../", "/", "${", "~"))


def _mode(item):
    """Return the mount mode segment, or None when absent.

    The mode is the last colon segment when it is a known option
    list; ``${VAR:-default}`` sources contain a colon of their own,
    so only a trailing segment made purely of option words counts.
    """
    tail = item.rsplit(":", 1)[-1]
    if re.fullmatch(r"(ro|rw|z|Z|shared|slave|private|rshared|rslave"
                    r"|rprivate|consistent|cached|delegated|nocopy)"
                    r"(,(ro|rw|z|Z|shared|slave|private|rshared|rslave"
                    r"|rprivate|consistent|cached|delegated|nocopy))*",
                    tail):
        return tail
    return None


def test_every_compose_bind_mount_is_read_only():
    bad, binds, seen_exceptions = [], 0, set()
    for compose in _compose_files():
        rel = compose.relative_to(ROOT).as_posix()
        lines = compose.read_text().splitlines()
        for item in _volume_items(lines):
            if not _is_bind(item):
                continue
            binds += 1
            source = item.split(":")[0]
            if (rel, source) in RW_BIND_EXCEPTIONS:
                seen_exceptions.add((rel, source))
                continue
            mode = _mode(item)
            if mode is None or "ro" not in mode.split(","):
                bad.append(f"{rel}: bind mount not read-only: {item}")
        # Long syntax: a `type: bind` item must carry read_only: true
        # before the next list item starts.
        for index, line in enumerate(lines):
            if not re.match(r"^\s+type:\s*bind\s*$", line):
                continue
            binds += 1
            window = []
            for follow in lines[index + 1:index + 8]:
                if re.match(r"^      - ", follow):
                    break
                window.append(follow)
            if not any(re.match(r"^\s+read_only:\s*true\s*$", w)
                       for w in window):
                bad.append(f"{rel}: long-syntax bind mount at line "
                           f"{index + 1} lacks read_only: true")
    stale = set(RW_BIND_EXCEPTIONS) - seen_exceptions
    if stale:
        bad.append(f"stale rw bind exceptions (mount gone): {sorted(stale)}")
    assert not bad, "\n".join(bad)
    assert binds >= 26, f"only {binds} bind mounts; stack deleted?"


def test_named_volumes_stay_writable():
    """The data volumes must not be frozen by an over-broad fix."""
    named = 0
    for compose in _compose_files():
        for item in _volume_items(compose.read_text().splitlines()):
            if _is_bind(item):
                continue
            named += 1
            mode = _mode(item)
            assert mode is None or "ro" not in mode.split(","), (
                f"{compose.name}: named volume made read-only: {item}")
    assert named >= 20, f"only {named} named volumes; stack deleted?"
