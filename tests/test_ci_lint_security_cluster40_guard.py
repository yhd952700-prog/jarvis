"""Services whose image already runs non-root pin that user explicitly.

No compose service carried a ``user:`` key, so every service's runtime
uid was whatever the pinned image happened to default to. Seven
services run images that already default to a non-root user
(prometheus/alertmanager/node-exporter: nobody 65534, grafana: 472,
loki: 10001); nothing stopped an image bump from silently returning
one of them to root, and the census read "user non-root 0/35" with no
way to tell image-default non-root from root. Pin the exact
image-default uid:gid on those seven -- no behaviour change today,
and a future image that defaults to root no longer changes the
runtime uid. The remaining services stay unpinned for recorded
reasons: postgres/redis entrypoints start as root and drop privileges
via gosu (they carry SETUID/SETGID/CHOWN for exactly that), nginx's
master binds and drops to its workers, cadvisor/promtail need host
reads, and etcd/qdrant/tempo/otel-collector/phoenix plus the
repo-built app images have no verified non-root default to pin yet.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# (compose path, service) -> exact pinned user (image default).
PINNED_USERS = {
    ("docker-compose.observability.yml", "prometheus"): "65534:65534",
    ("docker-compose.observability.yml", "alertmanager"): "65534:65534",
    ("docker-compose.observability.yml", "grafana"): "472:0",
    ("docker-compose.observability.yml", "loki"): "10001:10001",
    ("docker-compose.observability.yml", "node-exporter"): "65534:65534",
    ("infra/observability/docker-compose.yml", "prometheus"):
        "65534:65534",
    ("infra/observability/docker-compose.yml", "alertmanager"):
        "65534:65534",
}

COMPOSE_GLOBS = ("docker-compose*.yml", "infra/*/docker-compose.yml")


def _services():
    """Yield (relative path, service, block lines) for every service."""
    paths = sorted({p for pattern in COMPOSE_GLOBS
                    for p in ROOT.glob(pattern)})
    for compose in paths:
        rel = compose.relative_to(ROOT).as_posix()
        name, block, in_services = None, [], False
        for line in compose.read_text().splitlines() + [""]:
            if re.match(r"^services:\s*$", line):
                in_services = True
                continue
            if in_services and line and not line[0].isspace():
                in_services = False
            match = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line) \
                if in_services else None
            if match or not in_services:
                if name is not None:
                    yield rel, name, block
                name = match.group(1) if match else None
                block = []
                continue
            if name is not None:
                block.append(line)


def _pinned_user(block):
    found = [line.strip() for line in block
             if re.match(r"^    user:", line)]
    if not found:
        return None
    assert len(found) == 1, f"duplicate user keys: {found}"
    return found[0].split(":", 1)[1].strip().strip("\"'")


def test_image_default_non_root_users_pinned():
    seen = {}
    total = 0
    for rel, service, block in _services():
        total += 1
        user = _pinned_user(block)
        if user is not None:
            seen[(rel, service)] = user
    assert total >= 35, f"only {total} compose services found; " \
        "census floor broken (services deleted to shrink green?)"
    assert seen == PINNED_USERS, (
        f"pinned users drifted: {seen} != {PINNED_USERS}; pinning or "
        "unpinning a service user needs its image default verified "
        "and this registry updated in the same batch")


def test_no_service_pins_root_user():
    bad = []
    for rel, service, block in _services():
        user = _pinned_user(block)
        if user is None:
            continue
        uid = user.split(":", 1)[0]
        if uid in ("0", "root"):
            bad.append(f"{rel}: {service} pins root user {user!r}")
    assert not bad, "\n".join(bad)
