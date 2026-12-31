"""Compose resource limits have one authority per service.

Deployed Stack run 52968656926: every service failed compose
validation with "can't set distinct values on 'pids_limit' and
'deploy.resources.limits.pids'". Root cause is compose-go's
checkServiceResources: when ``pids_limit`` is set and a
``deploy.resources.limits`` block exists, an unset limits.pids
counts as 0 and contradicts pids_limit -- so the old shape
(pids_limit beside deploy memory/cpus limits, all 35 services)
is rejected by current compose even though no file ever wrote
limits.pids. The pids bound now lives only in
``deploy.resources.limits.pids``.

This guard is the static equivalent of compose-go's consistency
check for the legacy/deploy limit pairs (pids, memory, cpus,
memory reservation): no service may set both forms with distinct
values, and pids in particular must not return to the top level
beside a deploy limits block. The local host has no docker, so
authoritative ``docker compose config`` validation is NOT run
here; the Deployed Stack CI job is the true config check.
Floors stop the census from going green by deletion.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))
# legacy top-level key -> (deploy section, deploy key)
PAIRS = {
    "pids_limit": ("limits", "pids"),
    "mem_limit": ("limits", "memory"),
    "cpus": ("limits", "cpus"),
    "mem_reservation": ("reservations", "memory"),
}


def _services():
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for name, service in (doc.get("services") or {}).items():
            yield path, name, service or {}


def test_no_service_double_writes_resource_limits():
    assert len(COMPOSE) >= 11
    services = 0
    for path, name, service in _services():
        services += 1
        resources = ((service.get("deploy") or {}).get("resources")
                     or {})
        for legacy, (section, key) in PAIRS.items():
            if service.get(legacy) is None:
                continue
            block = resources.get(section)
            if block is None:
                continue
            # compose-go: unset deploy counterpart counts as 0/empty
            # and contradicts any legacy value.
            assert str(block.get(key)) == str(service[legacy]), (
                f"{path.name}:{name} sets both {legacy}="
                f"{service[legacy]!r} and deploy.resources.{section}."
                f"{key}={block.get(key)!r}; compose rejects distinct "
                f"values -- keep one authority")
    assert services >= 35


def test_pids_bound_lives_only_in_deploy_limits():
    bounded = 0
    for path, name, service in _services():
        assert service.get("pids_limit") is None, (
            f"{path.name}:{name} top-level pids_limit beside deploy "
            f"limits is rejected by compose-go (run 52968656926)")
        limits = (((service.get("deploy") or {}).get("resources")
                   or {}).get("limits") or {})
        assert isinstance(limits.get("pids"), int), (
            f"{path.name}:{name} missing deploy.resources.limits.pids")
        assert 1 <= limits["pids"] <= 1024
        bounded += 1
    assert bounded >= 35
