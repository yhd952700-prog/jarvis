"""Every qdrant service requires an API key, healthcheck included.

Ports were bound to loopback, known credential defaults removed and
the whole container hardening series pinned on every service in
earlier batches. Postgres and redis fail closed without a password
from the environment, grafana without an admin password -- but both
qdrant services (root infra stack and infra/qdrant) set no
``QDRANT__SERVICE__API_KEY`` at all, so anyone who can reach the
loopback port or join the bridge network could read, write and
delete every collection unauthenticated. The client side was
already wired: ``src/knowledge/memory.py`` passes ``QDRANT_API_KEY``
when set and ``.env.example`` documents it; only the server never
required it. Both services now take the key through fail-closed
environment interpolation (same shape as POSTGRES_PASSWORD /
REDIS_PASSWORD, no default), and the healthcheck sends the
``api-key`` header so it proves the authenticated endpoint answers,
exactly like the redis healthchecks prove an authenticated ping.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
API_KEY_ENV = re.compile(
    r"QDRANT__SERVICE__API_KEY=\$\{QDRANT_API_KEY:\?"
)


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


def test_every_qdrant_service_requires_api_key():
    bad, services, qdrant = [], 0, 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            text = "\n".join(block)
            if "qdrant/qdrant" not in text:
                continue
            qdrant += 1
            if not API_KEY_ENV.search(text):
                bad.append(f"{compose.name}:{name} no fail-closed API key")
            # The qdrant image ships no wget/curl, only bash: the
            # healthcheck speaks HTTP over /dev/tcp and expands the
            # api-key from the environment inside the container.
            if "api-key: %s" not in text \
                    or "/dev/tcp/127.0.0.1/6333" not in text \
                    or "$$QDRANT__SERVICE__API_KEY" not in text \
                    or "wget --" in text or "WGETRC=" in text:
                bad.append(f"{compose.name}:{name} healthcheck unauthenticated")
    assert services >= 35, f"only {services} services found, stack deleted?"
    assert qdrant >= 2, f"only {qdrant} qdrant services found"
    assert not bad, "; ".join(bad)
