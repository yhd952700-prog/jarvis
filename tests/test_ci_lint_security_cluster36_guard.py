"""Compose secrets must not ride in process argv.

Cluster31 moved the redis password out of the container command in
the compose file (``docker inspect`` no longer prints it) into the
environment, and cluster32 gave qdrant an API key. But the secret
still landed in argv at runtime: every redis server ran
``--requirepass "$REDIS_PASSWORD"`` as a long-lived process, every
redis healthcheck ran ``redis-cli -a "$REDIS_PASSWORD"`` every ten
seconds, and both qdrant healthchecks passed
``--header="api-key: $QDRANT__SERVICE__API_KEY"``. Argv is readable
from ``/proc/<pid>/cmdline`` by any process in the container and via
``docker top`` on the host, so the environment move only hid the
secret from one of the two places it was printed. Feed redis its
``requirepass`` through the stdin config (``redis-server -``, with
backslash/quote escaping so the exact password survives), give
redis-cli its documented ``REDISCLI_AUTH`` environment variable, and
give the qdrant healthcheck its header over bash ``/dev/tcp`` (the
qdrant image ships no wget/curl at all, so the earlier 0600
``WGETRC`` form could never pass; the key still expands from the
environment inside the container and never rides in argv). Pin all
three forms and ban the argv forms everywhere in compose.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Secret-in-argv forms that must never come back, in any service.
FORBIDDEN = [
    "--requirepass",
    "redis-cli -a",
    "--header",
]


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


def test_compose_secrets_not_in_argv():
    bad, services, redis, qdrant = [], 0, 0, 0
    for compose in _compose_files():
        rel = str(compose.relative_to(ROOT))
        lines = compose.read_text().splitlines()
        for name, block in _services(lines):
            services += 1
            where = f"{rel}: {name}"
            text = "\n".join(block)
            for form in FORBIDDEN:
                if form in text:
                    bad.append(f"{where} secret-in-argv form {form!r} present")
            image = next((line.split("image:", 1)[1].strip()
                          for line in block
                          if re.match(r"^    image:", line)), "")
            if image.startswith("redis:"):
                redis += 1
                if "printf 'requirepass" not in text \
                        or "redis-server -" not in text:
                    bad.append(
                        f"{where} redis server must take requirepass via "
                        "stdin config (printf | redis-server -), not argv")
                if "REDISCLI_AUTH=" not in text:
                    bad.append(
                        f"{where} redis healthcheck must use REDISCLI_AUTH "
                        "environment, not redis-cli -a argv")
            if image.startswith("qdrant/qdrant:"):
                qdrant += 1
                if "/dev/tcp/127.0.0.1/6333" not in text \
                        or "api-key: %s" not in text or "wget --" in text or "WGETRC=" in text:
                    bad.append(
                        f"{where} qdrant healthcheck must pass api-key via "
                        "bash /dev/tcp (image has no wget), not --header argv")
    assert not bad, "\n".join(bad)
    assert services >= 35, f"only {services} services; stack deleted?"
    assert redis >= 8, f"only {redis} redis services; stack deleted?"
    assert qdrant >= 2, f"only {qdrant} qdrant services; stack deleted?"
