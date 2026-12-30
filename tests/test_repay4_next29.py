"""repay4-next29: deleted model_gateway faces' test residue must be gone.

src.model_gateway.cost_optimizer / load_balancer / prompt_cache were
truly deleted earlier; 13 test files still imported them (top-level
imports break CI collection, indented ones fail at runtime, one loaded
the deleted file via spec_from_file_location). Deleted faces stay
deleted; their tests go, live tests in mixed files stay.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = {
    "src.model_gateway.cost_optimizer",
    "src.model_gateway.load_balancer",
    "src.model_gateway.prompt_cache",
}
FILES = [
    "tests/test_backend_five20_deadcode.py",
    "tests/test_cost_check_20261227.py",
    "tests/test_expiry_check_g_20261228.py",
    "tests/test_failover_check_b_20261227.py",
    "tests/test_failover_check_guards.py",
    "tests/test_loadbalance_check_20261226.py",
    "tests/test_model_gateway_deep.py",
    "tests/test_model_mlops.py",
    "tests/test_numpy_cosine_authority_equivalence.py",
    "tests/test_pool_check_b_20261227.py",
    "tests/test_pool_check_c_20261228.py",
    "tests/test_provider_normalization_core.py",
    "tests/test_size_sweep_20261226.py",
]


def test_no_residual_refs_to_deleted_model_gateway_faces():
    offenders = []
    for rel in FILES:
        path = ROOT / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for mod in DELETED:
            if mod in text or mod.replace(".", "/") + ".py" in text:
                offenders.append(f"{rel}:{mod}")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.ImportFrom) and node.module:
                mods = [node.module]
            elif isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            for mod in mods:
                if mod in DELETED:
                    offenders.append(f"{rel}:{node.lineno}:{mod}")
    assert offenders == []


def test_deleted_faces_stay_deleted():
    for mod in DELETED:
        rel = mod.replace(".", "/") + ".py"
        assert not (ROOT / rel).exists(), rel
