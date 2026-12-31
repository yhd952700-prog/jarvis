"""Compose stacks must not ship known credential defaults.

The main compose already required POSTGRES_PASSWORD with no default
(${POSTGRES_PASSWORD:?Set ... in .env}) and prod/grafana did the
same, but the infra stacks still hard-coded a literal Postgres
password (also inside the replica primary_conninfo), fell back to a
known Redis requirepass in seven places, and the main compose fell
back to SECRET_KEY=replace-me plus a known integrity key.  Anyone
with the repo knew those credentials; loopback binding (cluster14/15)
only narrowed who could reach them.  Require the operator to set
them in .env, same as the existing precedent.

The staging stack's documented throwaway JWT placeholder is the one
reviewed exception: it exists so a pure staging smoke test boots,
is labelled not-a-credential in that file, and the staging api is
loopback-bound.  Empty defaults (${VAR:-}) and *_FILE path vars are
not credential defaults.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_KNOWN_LITERALS = (
    "jarvis_secure_pass_2024",
    "jarvis_dev_redis_pass",
    "dev-integrity-key-change-in-production",
)
_FALLBACK = re.compile(
    r"\$\{([A-Z_]*(?:PASSWORD|SECRET|TOKEN|KEY)[A-Z_]*):-([^}]+)\}"
)
_ALLOWED_FALLBACKS = {("infra/staging/docker-compose.yml", "JARVIS_JWT_SECRET")}


def _compose_files():
    return sorted(ROOT.rglob("docker-compose*.yml"))


def test_no_known_credential_literals_in_compose():
    hits = []
    for path in _compose_files():
        text = path.read_text(encoding="utf-8")
        for literal in _KNOWN_LITERALS:
            if literal in text:
                hits.append((path.relative_to(ROOT).as_posix(), literal))
    assert hits == []


def test_no_credential_fallback_defaults_in_compose():
    hits = []
    for path in _compose_files():
        rel = path.relative_to(ROOT).as_posix()
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            for var, _default in _FALLBACK.findall(line):
                if var.endswith("_FILE"):
                    continue
                if (rel, var) in _ALLOWED_FALLBACKS:
                    continue
                hits.append((rel, var))
    assert hits == []
