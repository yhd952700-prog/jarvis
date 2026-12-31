"""Compose services must not download unpinned code at startup.

The grafana service set GF_INSTALL_PLUGINS=grafana-piechart-panel,
which fetches whatever the latest plugin release is from the network
on every container start -- unpinned external code in a stack where
every image is digest-pinned.  No provisioned dashboard uses a
piechart panel (only graph/stat), so the download bought nothing.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_DOWNLOAD = re.compile(
    r"GF_INSTALL_PLUGINS|pip install|apt-get install|apk add|npm install"
)


def _compose_files():
    files = sorted(ROOT.glob("docker-compose*.yml"))
    files += sorted(ROOT.glob("infra/*/docker-compose.yml"))
    return files


def test_no_compose_service_downloads_code_at_startup():
    offenders = []
    for path in _compose_files():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            if _DOWNLOAD.search(line):
                offenders.append((path.relative_to(ROOT).as_posix(), line.strip()))
    assert offenders == [], f"startup downloads in compose: {offenders}"


def test_compose_census_floor():
    # Anti delete-shrink: the guard above must keep seeing the stacks.
    assert len(_compose_files()) >= 11
