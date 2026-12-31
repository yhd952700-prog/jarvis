"""No compose command line carries an interpolated secret.

Ports were bound to loopback, known credential defaults removed and
the whole container hardening series pinned on every service in
earlier batches, and production redis already takes its password
from the environment. But seven other redis services still put
``--requirepass ${REDIS_PASSWORD...}`` on the command line and the
postgres replica put ``password=${POSTGRES_PASSWORD...}`` inside
``primary_conninfo``: compose interpolation bakes the real secret
into the container config, where ``docker inspect`` and
``docker compose config`` print it to anyone who can read container
metadata, long after the ``.env`` file itself was locked down. The
redis healthchecks also ran unauthenticated against a
password-protected server, so they never proved the server answers
an authenticated ping. Secrets reach these services through the
environment only (fail-closed interpolation, expanded by the shell
inside the container, exactly like production redis), the replica
reads its password from a 0600 pgpass file on the bounded tmpfs,
and every redis healthcheck authenticates.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRET_INTERPOLATION = re.compile(
    r"(?<!\$)\$\{[A-Za-z0-9_]*(PASSWORD|SECRET|TOKEN|API_KEY)[A-Za-z0-9_]*"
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


def test_no_secret_interpolated_into_compose_command():
    bad, services, redis = [], 0, 0
    for compose in _compose_files():
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{compose.relative_to(ROOT)}: {name}"
            text = "\n".join(block)
            in_command = False
            for line in block:
                if re.match(r"^    command:", line):
                    in_command = True
                elif re.match(r"^    [A-Za-z_]+:", line):
                    in_command = False
                if in_command and SECRET_INTERPOLATION.search(line):
                    bad.append(f"{where} secret interpolated into command: {line.strip()}")
            if "image: redis:" in text:
                redis += 1
                if "$$REDIS_PASSWORD" not in text:
                    bad.append(f"{where} redis password not from environment")
                if "REDIS_PASSWORD=" not in text and "REDIS_PASSWORD:" not in text:
                    bad.append(f"{where} redis environment lacks REDIS_PASSWORD")
                health = [l for l in block if "redis-cli" in l]
                if not health or not all("$$REDIS_PASSWORD" in l for l in health):
                    bad.append(f"{where} redis healthcheck not authenticated: {health}")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
    assert redis >= 8, f"only {redis} redis services; stack deleted?"
