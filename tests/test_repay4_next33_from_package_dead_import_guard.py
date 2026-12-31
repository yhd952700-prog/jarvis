"""repay4-next33: from-package imports of deleted submodules must go.

next28 guard only matched ast.ImportFrom.module, so
``from src.cost import cost_manager`` (module=src.cost) slipped past
and broke CI collection. This guard expands imported names to full
module paths, grep-prefiltered like next28.
"""
import ast
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEAD = ("src.cost.cost_tracker", "src.cost.cost_manager",
        "src.storage.backends", "src.audit", "src.compliance",
        "src.performance", "src.pipelines", "src.datasets",
        "src.feedback", "src.errors", "src.core", "src.mlops",
        "src.monitoring", "src.identity", "src.sre", "src.registry",
        "src.feature_store", "src.experiment_tracker",
        "src.prompt_cache")
NEEDLES = ("cost_tracker", "cost_manager", "backends", "audit",
           "compliance", "performance", "pipelines", "datasets",
           "feedback", "errors", "core", "mlops", "monitoring",
           "identity", "sre", "registry", "feature_store",
           "experiment_tracker", "prompt_cache")


def _hits():
    listed = set()
    for needle in NEEDLES:
        for base in ("tests", "scripts"):
            listed.update(subprocess.run(
                ["grep", "-rl", "--include=*.py", needle,
                 str(ROOT / base)],
                capture_output=True, text=True).stdout.splitlines())
    hits = []
    for p in sorted(pathlib.Path(x) for x in listed):
        if p.name == pathlib.Path(__file__).name:
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8",
                                         errors="ignore"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                base = node.module or ""
                mods = [base] + [f"{base}.{a.name}"
                                 for a in node.names]
            for m in mods:
                if m in DEAD or m.startswith(
                        tuple(d + "." for d in DEAD)):
                    hits.append(
                        f"{p.relative_to(ROOT)}:{node.lineno}:{m}")
    return sorted(set(hits))


def test_no_from_package_imports_of_deleted_modules():
    assert _hits() == []
