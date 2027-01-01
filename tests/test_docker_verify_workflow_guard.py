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


def test_redis_starts_via_entrypoint_for_data_ownership():
    # Run 53033434114: every redis crash-looped with "Can't open or
    # create append-only dir appendonlydir: Permission denied" (and
    # cluster nodes.conf likewise). The sh wrapper exec'd redis-server
    # directly as root, bypassing the image entrypoint's chown of
    # /data + gosu drop to the redis user; cap_drop: ALL leaves root
    # without DAC_OVERRIDE, so it cannot write the redis-owned volume.
    checked = 0
    for rel in ("docker-compose.infra.yml", "docker-compose.prod.yml",
                "infra/redis/docker-compose.yml"):
        for name, svc in (_compose(rel).get("services") or {}).items():
            if "redis:7" not in str((svc or {}).get("image", "")):
                continue
            checked += 1
            text = " ".join(svc["command"])
            # Run 53051644307: entrypoint as root crash-looped on
            # restart -- cap_drop ALL (no DAC_OVERRIDE) cannot traverse
            # the 0700 redis-owned appendonlydir in its find/chown.
            # Drop to redis first (gosu), top-level chown /data only.
            assert ("exec setpriv --reuid=redis --regid=redis --clear-groups docker-entrypoint.sh redis-server -"
                    in text), (rel, name)
            assert "chown redis:redis /data" in text, (rel, name)
            assert {"CHOWN", "SETGID", "SETUID"} <= set(
                svc.get("cap_add") or []), (rel, name)
            assert svc.get("cap_drop") == ["ALL"], (rel, name)
    assert checked == 8, checked


def test_qdrant_snapshots_path_inside_storage_volume():
    # Run 53033434114: qdrant panicked "Can't create Snapshots
    # directory: Read-only file system" -- read_only rootfs and the
    # default ./snapshots is outside the storage volume.
    checked = 0
    for rel in ("docker-compose.infra.yml",
                "infra/qdrant/docker-compose.yml"):
        for name, svc in (_compose(rel).get("services") or {}).items():
            if "qdrant/qdrant" not in str((svc or {}).get("image", "")):
                continue
            checked += 1
            env = svc.get("environment") or []
            assert ("QDRANT__STORAGE__SNAPSHOTS_PATH="
                    "/qdrant/storage/snapshots") in env, (rel, name)
            assert svc.get("read_only") is True, (rel, name)
    assert checked == 2, checked


def test_postgres_replica_entrypoint_runs_as_postgres():
    # Run 53033434114: replica crash-looped -- as root without
    # DAC_OVERRIDE/FOWNER (cap_drop: ALL) chmod after chown failed
    # EPERM and the entrypoint's find over the 0700 data dir died
    # with Permission denied after pg_basebackup had succeeded.
    replica = _compose(
        "infra/postgres/docker-compose.yml")["services"]["postgres-replica"]
    text = " ".join(replica["command"])
    assert "exec gosu postgres docker-entrypoint.sh postgres" in text
    assert text.index("chmod 0600 /tmp/.pgpass") < text.index(
        "chown postgres:postgres /tmp/.pgpass")
    assert "chmod 0700 /var/lib/postgresql/data" not in text


def test_postgres_entrypoint_runs_as_postgres():
    # Run 53051644307 infra job: postgres + redis crash-looped on
    # down/up persistence restart -- entrypoint as root without
    # DAC_OVERRIDE (cap_drop: ALL) died in find/chmod over the 0700
    # postgres-owned data dir (chmod Operation not permitted, find
    # Permission denied). Every postgres service must drop to the
    # postgres user before the entrypoint, like the replica already
    # did; a top-level chown keeps fresh volumes usable.
    checked = 0
    for rel in ("docker-compose.yml", "docker-compose.infra.yml",
                "docker-compose.prod.yml",
                "infra/postgres/docker-compose.yml"):
        for name, svc in (_compose(rel).get("services") or {}).items():
            if "postgres:15" not in str((svc or {}).get("image", "")):
                continue
            checked += 1
            text = " ".join(svc.get("command") or [])
            assert "exec gosu postgres docker-entrypoint.sh postgres" \
                in text, (rel, name, text)
            assert svc.get("cap_drop") == ["ALL"], (rel, name)
            # gosu + top-level chown need these caps; without them
            # the wrapper dies before the entrypoint.
            assert {"CHOWN", "SETGID", "SETUID"} <= set(
                svc.get("cap_add") or []), (rel, name)
            if "hot_standby" not in text:  # replica chowns its own way
                assert ("chown postgres:postgres "
                        "/var/lib/postgresql/data") in text, (rel, name)
    assert checked == 5, checked


def test_docker_verify_no_curl_pipe_grep_sigpipe():
    # Run 53051644307 production job: health/ready were ok, then
    # `curl .../ | grep -qi '<html'` died curl (23) Failure writing
    # output -- grep -q closes the pipe on first match, curl takes
    # SIGPIPE, pipefail fails the step. Probes must download to a
    # file and grep the file, never pipe curl into grep -q.
    deployed = (ROOT / ".github/workflows/"
                "deployed-stack-verification.yml").read_text(
                    encoding="utf-8")
    for line in (WORKFLOW + deployed).splitlines():
        assert not ("curl" in line and "| grep" in line), line
        assert not ("metrics/prometheus | grep" in line), line
