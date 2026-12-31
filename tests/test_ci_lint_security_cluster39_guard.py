"""The three repo-built app services run on a read-only root filesystem.

Cluster35 pinned ``read_only: true`` on every compose service except
the three repo-built app services, registered as the sole writable
exception because the gateway then wrote ``/app/logs`` and the plugin
registry inside ``/app/plugins``. Both paths have since moved to the
data volume: log files resolve under ``JARVIS_DATA_DIR`` (see
``config/logging.yaml``) and the plugin registry resolves through
``resolve_store_path`` under the workspace/data root, as do the auth
secrets, conversation/memory stores and every other state file. The
exception rationale expired, yet the root filesystems stayed writable:
a compromised or buggy gateway could rewrite its own source, config
or binaries in the container layer and persist the change across
restarts. Pin ``read_only: true`` on all three app services with
exactly the bounded tmpfs mounts their remaining scratch writes need
(``/tmp``, ``/app/logs``, ``/app/run``, ``/home/app/.cache``) and the
``/app/data`` state volume; cluster35's exception set is now empty.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# (compose path, service) -> state volume mount that must stay writable.
APP_SERVICES = {
    ("docker-compose.yml", "app"): "app_data:/app/data",
    ("docker-compose.prod.yml", "api"): "jarvis_data:/app/data",
    ("infra/staging/docker-compose.yml", "api"):
        "jarvis_staging_data:/app/data",
}

EXPECTED_TMPFS = [
    "/tmp:rw,noexec,nosuid,nodev,size=128m",
    "/app/logs:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/app/run:rw,noexec,nosuid,nodev,size=16m,mode=1777",
    "/home/app/.cache:rw,noexec,nosuid,nodev,size=16m,mode=1777",
]


def _service_block(lines, wanted):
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
            if name == wanted:
                return block
            name, block = (match.group(1) if match else None), []
            continue
        if name is not None:
            block.append(line)
    return None


def _list_items(block, key):
    items, active = [], False
    for line in block:
        if re.match(rf"^    {key}:\s*$", line):
            active = True
            continue
        if active:
            item = re.match(r"^      - (\S+)(\s.*)?$", line)
            if item:
                items.append(item.group(1))
                continue
            if line.strip() and not line.startswith("      "):
                active = False
    return items


def test_app_services_read_only_root_filesystem():
    bad = []
    for (rel, service), volume in sorted(APP_SERVICES.items()):
        compose = ROOT / rel
        if not compose.is_file():
            bad.append(f"{rel} missing; app service deleted?")
            continue
        block = _service_block(compose.read_text().splitlines(), service)
        if block is None:
            bad.append(f"{rel}: service {service} missing")
            continue
        found = [line.strip() for line in block
                 if re.match(r"^    read_only:", line)]
        if found != ["read_only: true"]:
            bad.append(f"{rel}: {service} read_only is {found}, "
                       "must be exactly ['read_only: true']")
        tmpfs = _list_items(block, "tmpfs")
        if tmpfs != EXPECTED_TMPFS:
            bad.append(f"{rel}: {service} tmpfs is {tmpfs}, "
                       f"must be exactly {EXPECTED_TMPFS}")
        if volume not in _list_items(block, "volumes"):
            bad.append(f"{rel}: {service} lost state volume {volume}; "
                       "read_only root needs the data volume writable")
    assert not bad, "\n".join(bad)


def test_no_writable_compose_exceptions_remain():
    guard35 = (ROOT / "tests"
               / "test_ci_lint_security_cluster35_guard.py").read_text()
    assert "WRITABLE_EXCEPTIONS = set()" in guard35, (
        "cluster35 writable-exception set must stay empty; a new "
        "writable service needs its own registered rationale")
