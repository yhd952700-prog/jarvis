"""Redis cluster nodes authenticate both ways, secret off argv.

The six-node cluster in infra/redis set only ``requirepass``
(cluster36 moved it into the stdin config so the secret stays out
of argv). ``requirepass`` gates clients; a replica syncing from
its master presents ``masterauth`` -- and after a failover the
promoted replica's followers present it too. With requirepass
alone the cluster can form but replica sync is unauthenticated,
so replication never happens while every healthcheck (PING with
the password) stays green.

Guard: every compose service running ``--cluster-enabled yes``
must carry both directives in its stdin config, and neither may
return to argv form (``--requirepass``/``--masterauth`` would put
the secret in the process list). Census floors stop the guard
going green by deletion. No docker on the local host, so a real
cluster sync is NOT proven here; that proof is owed to a stack
run after the exit push.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))


def _services():
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for name, service in (doc.get("services") or {}).items():
            yield path, name, service or {}


def _command_text(service):
    command = service.get("command") or ""
    if isinstance(command, list):
        return " ".join(str(part) for part in command)
    return str(command)


def test_cluster_nodes_carry_requirepass_and_masterauth():
    assert len(COMPOSE) >= 11
    services = 0
    cluster_nodes = 0
    for path, name, service in _services():
        services += 1
        text = _command_text(service)
        if "--cluster-enabled yes" not in text:
            continue
        cluster_nodes += 1
        assert "requirepass" in text, (
            f"{path.name}:{name} cluster node without requirepass")
        assert "masterauth" in text, (
            f"{path.name}:{name} cluster node without masterauth: "
            "replica sync presents masterauth, requirepass alone "
            "leaves replication unauthenticated")
        assert "--requirepass" not in text, (
            f"{path.name}:{name} secret back in argv")
        assert "--masterauth" not in text, (
            f"{path.name}:{name} secret back in argv")
    assert services >= 35
    assert cluster_nodes >= 6


def test_no_redis_secret_in_argv_anywhere():
    for path, name, service in _services():
        text = _command_text(service)
        assert "--requirepass" not in text, f"{path.name}:{name}"
        assert "--masterauth" not in text, f"{path.name}:{name}"
