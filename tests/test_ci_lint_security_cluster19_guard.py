"""Repo-built app containers drop all capabilities, no new privileges.

The Dockerfile already runs the gateway as non-root ``USER app`` on
unprivileged port 8080, and compose ports/credentials/images were
hardened in earlier batches, but no compose service set ``cap_drop``
or ``no-new-privileges``: the app container kept Docker's default
capability set (CHOWN, DAC_OVERRIDE, SETUID, NET_RAW, ...) and a
setuid binary could regain privileges. A compromised gateway should
have no capabilities to abuse. Every service built from this repo's
Dockerfile must drop ALL capabilities and set no-new-privileges, and
no compose service anywhere may run privileged or add back dangerous
capabilities.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DANGEROUS_CAPS = {"ALL", "SYS_ADMIN", "NET_ADMIN", "SYS_PTRACE", "DAC_OVERRIDE"}


def _services():
    """Yield (compose path, service name, block lines) per service."""
    for compose in sorted(ROOT.rglob("docker-compose*.yml")):
        lines = compose.read_text().splitlines()
        name, block = None, []
        in_services = False
        for line in lines + [""]:
            if re.match(r"^services:\s*$", line):
                in_services = True
                continue
            if in_services and line and not line[0].isspace():
                in_services = False
            match = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line) if in_services else None
            if match or not in_services:
                if name is not None:
                    yield compose.relative_to(ROOT), name, block
                name, block = (match.group(1) if match else None), []
                continue
            if name is not None:
                block.append(line)


def _is_repo_app(block):
    return any(re.match(r"^\s*dockerfile:\s*Dockerfile\s*$", l) for l in block)


def _list_items(block, key):
    items, active = [], False
    for line in block:
        if re.match(rf"^    {key}:\s*$", line):
            active = True
            continue
        if active:
            match = re.match(r"^\s*-\s*(\S+)\s*$", line)
            if match:
                items.append(match.group(1).strip("'\""))
            elif line.strip() and not line.lstrip().startswith("#"):
                active = False
    return items


def test_repo_app_services_drop_all_capabilities():
    bad, apps = [], 0
    for path, name, block in _services():
        if not _is_repo_app(block):
            continue
        apps += 1
        if "ALL" not in _list_items(block, "cap_drop"):
            bad.append(f"{path}: {name} missing cap_drop ALL")
        if "no-new-privileges:true" not in _list_items(block, "security_opt"):
            bad.append(f"{path}: {name} missing no-new-privileges:true")
    assert not bad, "\n".join(bad)
    assert apps >= 3, f"only {apps} repo-built app services; stack deleted?"


def test_no_compose_service_is_privileged_or_adds_dangerous_caps():
    bad = []
    for path, name, block in _services():
        for line in block:
            if re.match(r"^\s*privileged:\s*true\s*$", line):
                bad.append(f"{path}: {name} privileged: true")
        added = DANGEROUS_CAPS & set(_list_items(block, "cap_add"))
        if added:
            bad.append(f"{path}: {name} cap_add {sorted(added)}")
    assert not bad, "\n".join(bad)
