"""etcd peer port is never published to the host.

Both etcd definitions (docker-compose.infra.yml and
infra/etcd/docker-compose.yml) published the raft peer port
2380 on loopback beside the client port 2379. Peer traffic is
unauthenticated plaintext in this stack (no peer TLS, no auth),
and cluster members reach each other over the container
network by service name -- the host publish serves nothing and
hands any local process peer-level access to the cluster.
Loopback is not a boundary against local processes.

Guard: no compose service may publish container port 2380 in
any form, and every etcd service must still publish its client
port loopback-only (so the fix cannot go green by deleting
etcd). Census floors stop deletion-green. No docker on the
local host, so a real cluster boot is NOT proven here; that
proof is owed to a stack run after the exit push.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))


def _services():
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text()) or {}
        for name, svc in (doc.get("services") or {}).items():
            yield path, name, svc or {}


def _published(svc):
    for entry in svc.get("ports") or []:
        if isinstance(entry, dict):
            yield entry.get("host_ip"), int(entry["target"])
        else:
            parts = str(entry).split(":")
            yield (parts[0] if len(parts) == 3 else None), int(parts[-1])


def test_no_compose_publishes_etcd_peer_port():
    assert len(COMPOSE) >= 11
    services = list(_services())
    assert len(services) >= 35
    offenders = [
        f"{path.name}:{name}"
        for path, name, svc in services
        for _host, target in _published(svc)
        if target == 2380
    ]
    assert offenders == []


def test_etcd_client_port_stays_loopback_published():
    etcd = [
        (path, name, svc)
        for path, name, svc in _services()
        if "etcd" in str(svc.get("image", ""))
    ]
    assert len(etcd) >= 4
    published_client = [
        f"{path.name}:{name}"
        for path, name, svc in etcd
        for host, target in _published(svc)
        if target in (2379, 2378)
    ]
    assert published_client, "etcd client publish vanished"
    for path, name, svc in etcd:
        for host, target in _published(svc):
            assert host == "127.0.0.1", f"{path.name}:{name} {target}"
