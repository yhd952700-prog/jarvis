"""Backup/data face guard: pins + choose-one honesty."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_restic_winner_pin_and_honesty():
    from src.common.restic_status import (
        PINNED_VERSION, restic_status)
    assert PINNED_VERSION == "0.20.0"
    st = restic_status()
    assert st["pinned_version"] == "0.20.0"
    assert st["licence"] == "BSD-2-Clause"
    assert st["runs_restic"] is False
    assert st["approval_required"] is True
    assert "NOT_VERIFIED" in st["note"]
    assert "rclone loser not installed" in st["note"]


def test_polars_pin_and_honesty():
    from src.common.polars_status import (
        PINNED_VERSION, polars_status)
    assert PINNED_VERSION == "2.2.0"
    st = polars_status()
    assert st["pinned_version"] == "2.2.0"
    assert st["licence"] == "MIT"
    assert st["runs_polars"] is False
    assert st["bundled"] is False
    assert st["approval_required"] is True
    assert "NOT_VERIFIED" in st["note"]
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"polars==2.2.0"' in pyproject
    assert "dataframe = [" in pyproject


def test_pocs_and_workflow_pinned():
    restic = (ROOT / "scripts/restic_poc.py").read_text()
    polars = (ROOT / "scripts/polars_poc.py").read_text()
    wf = (ROOT / ".github/workflows/"
          "backup-data-verify.yml").read_text()
    assert "restic-manifest.json" in restic
    assert "sha256" in restic and "restore" in restic
    assert 'PINNED = "2.2.0"' in polars
    assert "scan_parquet" in polars and "SQLContext" in polars
    assert ":latest" not in restic and ":latest" not in polars
    # cluster25: hashed pin file, not a bare unhashed pip install
    assert "--require-hashes" in wf
    assert "packaging/ci-polars-poc-requirements.txt" in wf
    req = (ROOT / "packaging/ci-polars-poc-requirements.txt").read_text()
    assert "polars==2.2.0" in req and "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf


def test_rclone_loser_registered_not_installed():
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: rclone" in registry
    assert "loser to restic" in registry
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert "rclone" not in pyproject
