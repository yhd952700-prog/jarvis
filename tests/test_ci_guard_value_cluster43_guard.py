"""Guard: dot-segment tables live once, whole src tree (cluster43).

Cluster37/40 consolidated the ("", ".", "..") and (".", "..")
literals inside src/common, but twenty-three copies in nineteen
faces outside src/common kept spelling them inline (gateway files,
skill import, workspace, artifacts, adapters, tray, db_guard;
three set forms). One copy drifting would judge the same segment
traversal in one slice and a plain name in the next. Faces
reference policy_value.EMPTY_DOT_SEGMENTS / DOT_SEGMENTS instead;
membership semantics unchanged.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGETS = {("..", "."): "DOT_SEGMENTS",
           ("", "..", "."): "EMPTY_DOT_SEGMENTS"}
FACES = {
    "src/ai/knowledge/service.py": "DOT_SEGMENTS",
    "src/ai/team_service.py": "DOT_SEGMENTS",
    "src/ai/tools_local.py": "DOT_SEGMENTS",
    "src/ai/workspace.py": "EMPTY_DOT_SEGMENTS",
    "src/artifacts/index.py": "EMPTY_DOT_SEGMENTS",
    "src/artifacts/report.py": "EMPTY_DOT_SEGMENTS",
    "src/computer/terminal/path_utils.py": "DOT_SEGMENTS",
    "src/desktop/tray_state.py": "EMPTY_DOT_SEGMENTS",
    "src/gateway/files.py": "EMPTY_DOT_SEGMENTS",
    "src/gateway/skill_import.py": "EMPTY_DOT_SEGMENTS",
    "src/gateway/text_tools_api.py": "DOT_SEGMENTS",
    "src/gateway/tus_uploads.py": "DOT_SEGMENTS",
    "src/integrations/base_adapter.py": "DOT_SEGMENTS",
    "src/integrations/discord_adapter.py": "DOT_SEGMENTS",
    "src/integrations/paperclip/account_handle.py": "DOT_SEGMENTS",
    "src/integrations/slack_adapter.py": "DOT_SEGMENTS",
    "src/observability/death_report.py": "DOT_SEGMENTS",
    "src/selfupgrade/paths.py": "DOT_SEGMENTS",
    "src/tech_ops/db_guard.py": "DOT_SEGMENTS",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and tuple(sorted(vals)) in TARGETS):
                hits.append(node.lineno)
    return hits


def test_no_literal_dot_segment_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        if path == SRC / "common" / "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(
                f"{path.relative_to(ROOT)}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 19
    for name, authority in sorted(FACES.items()):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert authority in src, name
    files_src = (ROOT / "src/gateway/files.py").read_text(
        encoding="utf-8")
    assert "DOT_SEGMENTS" in files_src


def test_authority_values():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in (
                        "DOT_SEGMENTS", "EMPTY_DOT_SEGMENTS"):
                    found[target.id] = ast.literal_eval(node.value)
    assert found == {"DOT_SEGMENTS": (".", ".."),
                     "EMPTY_DOT_SEGMENTS": ("", ".", "..")}
