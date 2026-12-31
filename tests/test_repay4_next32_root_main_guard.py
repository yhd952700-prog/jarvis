"""repay4-next32: root entry scripts must not import deleted modules.

src.core was truly deleted in an earlier repay4 batch, but root main.py
(the metrics CLI copied by the Dockerfile) still imported
src.core.lifecycle.LifecycleManager at module level, so even
``python main.py --help`` died with ModuleNotFoundError. The next31
guard only scanned tests/ and scripts/; root *.py was the blind spot.
This guard AST-scans root *.py for imports of deleted modules and pins
the metrics CLI commands to the live MetricsApplication surface.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = ("src.audit", "src.compliance", "src.performance",
           "src.storage", "src.pipelines", "src.datasets",
           "src.feedback", "src.errors", "src.core", "src.mlops",
           "src.monitoring", "src.identity", "src.sre",
           "src.prompt_cache", "src.feature_store",
           "src.experiment_tracker")


def _offenders():
    bad = []
    for path in sorted(ROOT.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods = [node.module]
            for mod in mods:
                if any(mod == d or mod.startswith(d + ".") for d in DELETED):
                    bad.append(f"{path.name}:{node.lineno} {mod}")
    return bad


def test_no_deleted_module_imports_in_root_scripts():
    assert _offenders() == []


def test_metrics_cli_commands_match_live_surface():
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    choices = None
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "choices":
            choices = [e.value for e in node.value.elts
                       if isinstance(e, ast.Constant)]
    assert choices == ["health", "ready", "record"]
