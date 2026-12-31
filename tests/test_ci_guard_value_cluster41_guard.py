"""Guard: concrete pathlib type-name pair lives once (cluster41).

Twenty-five judgement faces spelled ("PosixPath", "WindowsPath")
inline beside policy_value to accept exact concrete paths while
refusing Path subclasses/fakes. One copy drifting (PurePosixPath
creeping in, WindowsPath dropped) would judge the same path
object differently per slice. Faces reference
policy_value.CONCRETE_PATH_TYPE_NAMES instead of re-spelling the
pair. The ("Path", "PosixPath", "WindowsPath") triple is a
different judgement and stays separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGET = ("PosixPath", "WindowsPath")
FACES = {
    'audit_value.py',
    'boot_value.py',
    'cache_value.py',
    'compat_value.py',
    'confirm_value.py',
    'content_value.py',
    'database_value.py',
    'diagnostics_value.py',
    'disk_pressure.py',
    'exit_value.py',
    'golden_value.py',
    'icon_value.py',
    'image_value.py',
    'ingest_value.py',
    'local_proof_ipc.py',
    'microsoft_value.py',
    'observe_value.py',
    'patch_value.py',
    'path_value.py',
    'radar_value.py',
    'shortcut_value.py',
    'stop_value.py',
    'uninstall_value.py',
    'watch_value.py',
    'zip_value.py',
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts) == 2
                    and sorted(vals) == sorted(TARGET)):
                hits.append(node.lineno)
    return hits


def test_no_literal_concrete_path_type_name_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 25
    for name in sorted(FACES):
        src = (COMMON / name).read_text(encoding="utf-8")
        assert "CONCRETE_PATH_TYPE_NAMES" in src, name


def test_authority_value():
    tree = ast.parse(
        (COMMON / "policy_value.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name)
                        and t.id == "CONCRETE_PATH_TYPE_NAMES"
                        for t in node.targets)):
            assert ast.literal_eval(node.value) == TARGET
            return
    raise AssertionError("CONCRETE_PATH_TYPE_NAMES missing")
