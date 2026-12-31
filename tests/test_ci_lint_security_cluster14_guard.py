"""Infra compose ports must not publish datastores on all interfaces.

docker-compose.infra.yml published Postgres (literal known password),
Redis (known default password), Qdrant and etcd (no auth) as
"5432:5432" style specs, which Docker binds on every host interface --
LAN-reachable datastores with published credentials / no credentials.
The observability stack and the prod api already bind loopback only;
infra follows the same precedent.  Host-side dev tools keep working
via 127.0.0.1 and container-to-container traffic uses the compose
network, so nothing legitimate needs the LAN exposure.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The only intentional all-interfaces publications: the app entry in
# the main compose and the public nginx edge in prod.  Anything else
# appearing here must be a deliberate, reviewed addition to this set.
_ALLOWED_ALL_INTERFACES = {
    ("docker-compose.yml", "8080:8080"),
    ("docker-compose.prod.yml", "${JARVIS_NGINX_HOST_PORT:-80}:80"),
}

_PORT_SPEC = re.compile(r'^\s*-\s*"([^"]+:\d+)"\s*(?:#.*)?$')


def _published_specs():
    specs = []
    for path in sorted(ROOT.rglob("docker-compose*.yml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            match = _PORT_SPEC.match(line)
            if match:
                specs.append((path.relative_to(ROOT).as_posix(), match.group(1)))
    return specs


def _is_loopback(spec):
    return spec.startswith(("127.0.0.1:", "[::1]:"))


def test_no_unreviewed_all_interfaces_publication():
    offenders = [
        (name, spec)
        for name, spec in _published_specs()
        if not _is_loopback(spec)
        and (name, spec) not in _ALLOWED_ALL_INTERFACES
    ]
    assert offenders == [], (
        "compose ports published on all interfaces (bind 127.0.0.1: "
        f"or review into the allowlist): {offenders}"
    )


def test_infra_datastores_still_published_on_loopback():
    infra = {
        spec
        for name, spec in _published_specs()
        if name == "docker-compose.infra.yml"
    }
    expected = {
        f"127.0.0.1:{port}:{port}"
        # etcd peer 2380 is raft-internal, deliberately unpublished.
        for port in (5432, 6379, 6333, 6334, 2379)
    }
    assert infra == expected
