"""Guard: Windows reserved device stems live once (cluster36).

Seventeen judgement faces copied the device-stem table beside
policy_value and drifted: some lacked CONIN$/CONOUT$/CLOCK$, some
COM0/LPT0, so the same device name judged reserved in one slice
and a plain file in the next. Faces alias
policy_value.WINDOWS_RESERVED_STEMS[_LOWER] instead of re-spelling
the table. Inline membership tuples inside functions (backup /
budget path checks) are recorded candidates, not this batch.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
CORE = {"con", "prn", "aux", "nul"}
FACES = {
    "attachment_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "index_value.py": "WINDOWS_RESERVED_STEMS",
    "log_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "mutex_value.py": "WINDOWS_RESERVED_STEMS",
    "sanitize_value.py": "WINDOWS_RESERVED_STEMS",
    "scan_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "zip_value.py": "WINDOWS_RESERVED_STEMS",
    "installer_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "tray_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "archive_value.py": "WINDOWS_RESERVED_STEMS",
    "path_value.py": "WINDOWS_RESERVED_STEMS",
    "gitlab_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "trial_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "file_value.py": "WINDOWS_RESERVED_STEMS_LOWER",
    "plugin_value.py": "WINDOWS_RESERVED_STEMS",
}


def test_no_module_level_device_table_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            for sub in ast.walk(node.value):
                if isinstance(sub, (ast.Tuple, ast.List, ast.Set)):
                    vals = {e.value.lower() for e in sub.elts
                            if isinstance(e, ast.Constant)
                            and isinstance(e.value, str)}
                    if CORE <= vals:
                        offenders.append(path.name)
    assert offenders == []


def test_faces_alias_authority():
    for name, auth in FACES.items():
        text = (COMMON / name).read_text(encoding="utf-8")
        assert f"import {auth}" in text, name
        assert auth in text.split(f"import {auth}", 1)[1], name


def test_authority_value():
    tree = ast.parse((COMMON / "policy_value.py").read_text(
        encoding="utf-8"))
    names = {t.id for node in tree.body
             if isinstance(node, ast.Assign)
             for t in node.targets if isinstance(t, ast.Name)}
    assert "WINDOWS_RESERVED_STEMS" in names
    assert "WINDOWS_RESERVED_STEMS_LOWER" in names
