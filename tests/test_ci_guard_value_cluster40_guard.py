"""Guard: dot-segment pair lives once (cluster40).

Forty-eight judgement faces spelled (".", "..") inline beside
policy_value -- the pair judged traversal everywhere a path
segment, name or label is checked. One copy drifting (dropping
"..", adding "") would split which segments read traversal per
slice. Faces reference policy_value.DOT_SEGMENTS instead of
re-spelling the pair. The ("", ".", "..") triple is a different
judgement (EMPTY_DOT_SEGMENTS, cluster37) and stays separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGET = (".", "..")
FACES = {
    'api_usage_value.py',
    'attachment_value.py',
    'box_value.py',
    'cache_value.py',
    'calendar_value.py',
    'callback_value.py',
    'catalog_value.py',
    'cert_value.py',
    'channel_value.py',
    'clickup_value.py',
    'compat_value.py',
    'crm_value.py',
    'cron_value.py',
    'download_value.py',
    'dropbox_value.py',
    'executor_value.py',
    'fence_value.py',
    'filename_value.py',
    'installer_value.py',
    'intel_value.py',
    'lease_value.py',
    'lock_value.py',
    'log_value.py',
    'manifest_value.py',
    'market_value.py',
    'mascot_value.py',
    'network_value.py',
    'notify_value.py',
    'oauth_value.py',
    'path_glob.py',
    'path_quote.py',
    'path_value.py',
    'permission_value.py',
    'preset_value.py',
    'preview_value.py',
    'principal_names.py',
    'profile_value.py',
    'provider_value.py',
    'restore_value.py',
    'resumable_upload.py',
    'rss_value.py',
    'schema_value.py',
    'settings_value.py',
    'shell_value.py',
    'uninstall_value.py',
    'upgrade_value.py',
    'usage_value.py',
    'vault_value.py',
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


def test_no_literal_dot_segment_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 48
    for name in sorted(FACES):
        src = (COMMON / name).read_text(encoding="utf-8")
        assert "DOT_SEGMENTS" in src, name


def test_authority_value():
    tree = ast.parse(
        (COMMON / "policy_value.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name)
                        and t.id == "DOT_SEGMENTS"
                        for t in node.targets)):
            assert ast.literal_eval(node.value) == TARGET
            return
    raise AssertionError("DOT_SEGMENTS missing")
