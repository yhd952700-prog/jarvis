"""Every published compose port is loopback-only, one exception.

The default docker-compose.yml published the app as "8080:8080"
(all interfaces) while prod binds its api loopback behind nginx
and staging binds loopback. Jarvis opens straight to the console
with no login wall, so the all-interfaces publish handed anyone
on the LAN full agent control from the first `docker compose up`.

Guard: census every compose file; every published port must carry
a loopback host_ip, except the single registered front door
(docker-compose.prod.yml nginx target 80). Census floors stop
deletion-green. No docker on the local host, so a real stack
boot is NOT proven here; that proof is owed after the exit push.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))
LOOPBACK = {"127.0.0.1", "::1", "[::1]"}
FRONT_DOOR = ("docker-compose.prod.yml", "nginx", 80)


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
            # Drop ${VAR:-default} so its colon cannot fake a host.
            text = re.sub(r"\$\{[^}]*\}", "0", str(entry)).split("/")[0]
            parts = text.rsplit(":", 2)
            if len(parts) == 3:
                yield parts[0], int(parts[2])
            elif len(parts) == 2:
                yield None, int(parts[1])
            else:
                yield None, int(parts[0])


def test_published_ports_loopback_except_front_door():
    assert len(COMPOSE) >= 11
    services = list(_services())
    assert len(services) >= 35
    published = [
        (path.name, name, host, target)
        for path, name, svc in services
        for host, target in _published(svc)
    ]
    assert len(published) >= 20
    offenders = [
        f"{fname}:{name} host={host} target={target}"
        for fname, name, host, target in published
        if host not in LOOPBACK
        and (fname, name, target) != FRONT_DOOR
    ]
    assert offenders == []


def test_default_app_stays_loopback_published():
    app = [
        (path, svc) for path, name, svc in _services()
        if path.name == "docker-compose.yml" and name == "app"
    ]
    assert len(app) == 1
    assert list(_published(app[0][1])) == [("127.0.0.1", 8080)]
