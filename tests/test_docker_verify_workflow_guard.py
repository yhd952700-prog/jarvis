"""Docker Verify workflow agrees with the compose files it runs.

Run 53004907392: all 8 jobs died at ``docker compose config -q``
with "can't set distinct values on 'pids_limit' and
'deploy.resources.limits.pids'" (fixed in the compose files, pinned
by cluster46). Because every job died at config, the downstream
steps had never run, and four latent mismatches were waiting behind
it. This guard pins the workflow/compose agreement so they cannot
drift apart again:

- kafka's compose file is comments-only (0 services); ``compose
  config`` rejects an empty file, so it must stay out of the static
  config loop and stay labelled NOT_VERIFIED, never green.
- postgres probes must use the database the compose files create
  (``POSTGRES_DB=jarvis_ai_os``), not a name nothing creates.
- the etcd cluster must declare one identical initial-cluster
  membership on every member and listen for clients on 2379 (the
  port ``etcdctl endpoint health`` probes by default).
- the postgres replica must clone with ``pg_basebackup -R`` (real
  standby); the old form initdb'd an empty volume and passed the
  invalid GUC ``-c replication=database``.
- qdrant healthchecks must not call wget/curl (the image ships
  neither, only bash).

No docker on the local host: authoritative runtime proof is the
Docker Verify workflow on Actions after the exit push.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/docker-verify.yml").read_text(
    encoding="utf-8")


def _compose(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8")) or {}


def test_kafka_not_in_static_config_loop_but_labelled():
    kafka = _compose("infra/kafka/docker-compose.yml")
    assert not (kafka.get("services") or {}), (
        "kafka gained services; put it back in the static config loop "
        "and give it a runtime job instead of the NOT_VERIFIED label")
    loop = re.search(r'files="([^"]+)"', WORKFLOW, re.S)
    assert loop, "static config file list not found"
    assert "kafka" not in loop.group(1)
    assert "infra/kafka/docker-compose.yml NOT_VERIFIED" in WORKFLOW


def test_postgres_probes_use_created_database():
    for rel in ("docker-compose.infra.yml",
                "infra/postgres/docker-compose.yml"):
        for name, svc in (_compose(rel).get("services") or {}).items():
            env = (svc or {}).get("environment") or {}
            if isinstance(env, dict) and "POSTGRES_DB" in env:
                assert env["POSTGRES_DB"] == "jarvis_ai_os", (rel, name)
    probe_dbs = re.findall(r"psql -U jarvis -d (\S+)", WORKFLOW)
    assert probe_dbs, "no postgres probes found in workflow"
    assert set(probe_dbs) == {"jarvis_ai_os"}, probe_dbs


def test_etcd_cluster_membership_and_client_port():
    services = _compose("infra/etcd/docker-compose.yml")["services"]
    assert len(services) == 3
    memberships = set()
    for name, svc in services.items():
        cmd = svc["command"]
        text = cmd if isinstance(cmd, str) else " ".join(cmd)
        memberships.add(re.search(r"--initial-cluster=(\S+)", text).group(1))
        assert "--listen-client-urls=http://0.0.0.0:2379" in text, name
    assert len(memberships) == 1, memberships
    members = memberships.pop().split(",")
    assert len(members) == 3, members


def test_postgres_replica_is_real_standby():
    services = _compose("infra/postgres/docker-compose.yml")["services"]
    replica = services["postgres-replica"]
    text = " ".join(replica["command"])
    assert "pg_basebackup" in text and " -R " in text
    assert "replication=database" not in text
    assert replica["depends_on"]["postgres-primary"]["condition"] == (
        "service_healthy")
    primary_volumes = services["postgres-primary"]["volumes"]
    assert any("init-replication-hba.sh" in v for v in primary_volumes)
    assert (ROOT / "infra/postgres/init-replication-hba.sh").exists()


def test_qdrant_healthcheck_uses_bash_tcp_not_wget():
    checked = 0
    for rel in ("docker-compose.infra.yml",
                "infra/qdrant/docker-compose.yml"):
        for name, svc in (_compose(rel).get("services") or {}).items():
            if "qdrant/qdrant" not in str((svc or {}).get("image", "")):
                continue
            checked += 1
            test = " ".join(svc["healthcheck"]["test"])
            assert "/dev/tcp/127.0.0.1/6333" in test, (rel, name)
            assert "wget --" not in test and "curl" not in test, (rel, name)
    assert checked == 2
