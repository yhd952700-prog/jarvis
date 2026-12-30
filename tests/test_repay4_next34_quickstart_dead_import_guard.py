"""repay4-next34: quickstart/registry must not promise deleted modules.

src.performance and src.audit were truly deleted, but docs/quickstart.md
still told users to import src.performance (self-check + benchmark) and
capability-registry OPEN-003 still claimed src.audit was importable.
Delete-face配套 missed user-facing docs/registry; this guard pins both.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEAD = ("src.performance", "src.audit", "src.pipelines", "src.datasets",
        "src.feedback", "src.errors", "src.core", "src.mlops",
        "src.monitoring", "src.identity", "src.sre", "src.registry",
        "src.feature_store", "src.experiment_tracker", "src.prompt_cache",
        "src.compliance", "src.storage.backends",
        "src.cost.cost_manager", "src.cost.cost_tracker")


def _module_exists(mod):
    rel = mod.replace(".", "/")
    return (ROOT / (rel + ".py")).exists() or (
        ROOT / rel / "__init__.py").exists()


def test_quickstart_imports_resolve():
    text = (ROOT / "docs" / "quickstart.md").read_text(encoding="utf-8")
    mods = sorted(set(re.findall(r"from (src\.[\w.]+) import", text)))
    assert mods, "quickstart should keep real self-check imports"
    dead = [m for m in mods if not _module_exists(m)]
    assert dead == []


def test_registry_does_not_claim_deleted_importable():
    text = (ROOT / "capability-registry.yaml").read_text(encoding="utf-8")
    claims = [d for d in DEAD
              if re.search(rf"from {re.escape(d)} import .*可用", text)]
    assert claims == []
    block = text.split("id: OPEN-003", 1)[1].split("- id:", 1)[0]
    assert "status: RESOLVED" in block
