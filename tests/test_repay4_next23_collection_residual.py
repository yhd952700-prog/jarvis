"""repay4-next23: function-internal imports of deleted faces must be gone.

next21/next22 cleared top-level imports of src.datasets/feedback and
src.errors/core/storage; 14 indented imports survived in 8 files and
would fail at runtime. Deleted faces stay deleted; their tests go too.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = {"errors", "core", "storage", "datasets", "feedback",
           "audit", "performance"}
DELETED_MODULES = {"src.model_gateway.prompt_cache"}
FILES = [
    "tests/consistency/_crash_child.py",
    "tests/consistency/test_crash_consistency.py",
    "tests/test_backend_five19_deadcode.py",
    "tests/test_expiry_sweep2.py",
    "tests/test_factory_check_guards.py",
    "tests/test_shutdown_check_20261227.py",
    "tests/test_storage_check_guards.py",
    "tests/test_ttl_check_guards.py",
]


def test_no_residual_imports_of_deleted_faces():
    offenders = []
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.ImportFrom) and node.module:
                mods = [node.module]
            elif isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            for mod in mods:
                parts = mod.split(".")
                if mod in DELETED_MODULES or (parts[0] == "src" and len(parts) > 1
                        and parts[1] in DELETED):
                    offenders.append(f"{rel}:{node.lineno}:{mod}")
    assert offenders == []


def test_deleted_faces_stay_deleted():
    for name in DELETED:
        assert not (ROOT / "src" / name).exists(), name
