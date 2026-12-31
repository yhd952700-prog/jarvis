"""No compose service mounts the host runtime socket directory.

cAdvisor mounted /var/run:/var/run:ro. A read-only bind does not
block connecting to a unix socket inside it, and /var/run holds
docker.sock: the full Docker daemon API (create a privileged
container = host root) for anything that compromises cAdvisor,
whose own UI/API has no auth. Host and cgroup metrics come from
/sys and /rootfs; the socket mount only added container labels.

Guard: census every compose file; no volume host source may be
/var/run or /run, or name a container-runtime socket
(docker/podman/containerd), in short or long syntax. tmpfs
entries (e.g. /var/run/postgresql) are not volumes and stay
allowed. Census floors stop deletion-green. No docker on the
local host, so a real stack boot is NOT proven here; that proof
is owed after the exit push.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))
SOCKET_NAMES = ("docker.sock", "podman.sock", "containerd.sock")
RUNTIME_DIRS = ("/var/run", "/run")


def _services():
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text()) or {}
        for name, svc in (doc.get("services") or {}).items():
            yield path, name, svc or {}


def _volume_sources(svc):
    for entry in svc.get("volumes") or []:
        if isinstance(entry, dict):
            yield str(entry.get("source") or "")
        else:
            text = re.sub(r"\$\{[^}]*\}", "0", str(entry))
            yield text.split(":", 1)[0]


def _is_runtime_socket(source):
    src = source.rstrip("/")
    if src in RUNTIME_DIRS:
        return True
    if any(src == d or src.startswith(d + "/") for d in RUNTIME_DIRS):
        return any(name in src for name in SOCKET_NAMES)
    return any(name in src for name in SOCKET_NAMES)


def test_no_runtime_socket_mounts():
    assert len(COMPOSE) >= 11
    services = list(_services())
    assert len(services) >= 35
    sources = [
        (path.name, name, src)
        for path, name, svc in services
        for src in _volume_sources(svc)
    ]
    assert len(sources) >= 20
    offenders = [
        f"{fname}:{name} source={src}"
        for fname, name, src in sources
        if _is_runtime_socket(src)
    ]
    assert offenders == []


def test_cadvisor_keeps_host_metrics_without_socket():
    cadvisor = [
        svc for path, name, svc in _services()
        if path.name == "docker-compose.observability.yml"
        and name == "cadvisor"
    ]
    assert len(cadvisor) == 1
    sources = list(_volume_sources(cadvisor[0]))
    assert "/sys" in sources
    assert not any(_is_runtime_socket(src) for src in sources)
