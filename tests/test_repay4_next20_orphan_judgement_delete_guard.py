"""repay4-next20: orphan judgement modules for deleted faces stay deleted.

aggregation_value judged src/pipelines (deleted repay4-next16);
inventory_value judged PCI inventory (deleted repay4-next14).
Zero references in src/scripts/tests/sidecar/packaging/installer.
Mature triggers: Airflow/Beam (Apache-2.0), compliance-trestle
(Apache-2.0); hand-written judgement not revived.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = ["src/common/aggregation_value.py", "src/common/inventory_value.py"]
NAMES = ["aggregation_value", "inventory_value"]


def test_orphan_judgement_modules_deleted():
    for rel in DELETED:
        assert not (ROOT / rel).exists(), rel


def test_no_references_remain():
    hits = []
    for base in ["src", "scripts", "sidecar", "packaging", "installer"]:
        for path in (ROOT / base).rglob("*.py"):
            text = path.read_text(errors="ignore")
            for name in NAMES:
                if name in text:
                    hits.append(f"{path.relative_to(ROOT)}:{name}")
    assert hits == []
