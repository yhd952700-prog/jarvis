"""Subdirectory compose files must not publish on all interfaces either.

Cluster14 bound the root docker-compose.infra.yml datastores to
loopback, but its guard only globbed the repo root.  The per-service
stacks under infra/*/docker-compose.yml kept publishing etcd (no
auth), Postgres (literal known password), Qdrant (no auth), Redis
(known default password), Prometheus with the admin/lifecycle APIs
enabled, Alertmanager and the staging api (dev placeholder secret)
as "2379:2379" style specs -- Docker binds those on every host
interface, so the whole LAN could reach them.  Host-side tools keep
working via 127.0.0.1 and container-to-container traffic uses the
compose networks, so nothing legitimate needs the LAN exposure.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The only intentional all-interfaces publications (same reviewed set
# as the cluster14 guard): the app entry in the main compose and the
# public nginx edge in prod.
_ALLOWED_ALL_INTERFACES = {
    ("docker-compose.yml", "8080:8080"),
    ("docker-compose.prod.yml", "${JARVIS_NGINX_HOST_PORT:-80}:80"),
}

_PORT_SPEC = re.compile(r'^\s*-\s*"([^"]+:\d+)"\s*(?:#.*)?$')


def _published_specs():
    specs = []
    for path in sorted(ROOT.rglob("docker-compose*.yml")):
        rel = path.relative_to(ROOT).as_posix()
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            match = _PORT_SPEC.match(line)
            if match:
                specs.append((rel, match.group(1)))
    return specs


def _is_loopback(spec):
    return spec.startswith(("127.0.0.1:", "[::1]:"))


def test_no_unreviewed_all_interfaces_publication_anywhere():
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


def test_infra_subdir_stacks_still_published_on_loopback():
    infra = {
        (name, spec)
        for name, spec in _published_specs()
        if name.startswith("infra/")
    }
    expected = {
        ("infra/etcd/docker-compose.yml", "127.0.0.1:2379:2379"),
        ("infra/etcd/docker-compose.yml", "127.0.0.1:2380:2380"),
        ("infra/observability/docker-compose.yml", "127.0.0.1:9090:9090"),
        ("infra/observability/docker-compose.yml", "127.0.0.1:9093:9093"),
        ("infra/postgres/docker-compose.yml", "127.0.0.1:5432:5432"),
        ("infra/postgres/docker-compose.yml", "127.0.0.1:5433:5432"),
        ("infra/qdrant/docker-compose.yml", "127.0.0.1:6333:6333"),
        ("infra/qdrant/docker-compose.yml", "127.0.0.1:6334:6334"),
        ("infra/redis/docker-compose.yml", "127.0.0.1:6379:6379"),
        ("infra/staging/docker-compose.yml", "127.0.0.1:8080:8080"),
    }
    assert infra == expected
