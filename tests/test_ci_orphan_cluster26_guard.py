"""ci-orphan-cluster26: deleted config templates stay excluded defensively.

ci-orphan-cluster24 deleted config/docker.env and config/nginx.conf
(second copies; live authorities are .env.example and
nginx.conf/jarvis.conf) but left both names as non-defensive entries
in stage_payload.CONFIG_EXCLUDES. The excludes contract
(tests/test_stage_payload_config_excludes.py) requires every
non-defensive entry to match a real config/ entry, so the deletion
left that test red with dead=['docker.env', 'nginx.conf'].

The names must stay in CONFIG_EXCLUDES (a stray local copy on a
build machine must still never ship, and verify_payload_clean's
FORBIDDEN_CONFIG_NAMES mirrors nginx.conf), so they belong in
CONFIG_EXCLUDES_DEFENSIVE alongside the other runtime/local files.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DELETED = ("docker.env", "nginx.conf")


def _stage_lists():
    tree = ast.parse(
        (ROOT / "packaging" / "stage_payload.py").read_text(encoding="utf-8"))
    vals = {}
    for node in tree.body:
        target = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target = node.target.id
        elif isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name):
            target = node.targets[0].id
        if target in ("CONFIG_EXCLUDES", "CONFIG_EXCLUDES_DEFENSIVE"):
            value = node.value
            if isinstance(value, ast.Call):
                value = value.args[0]
            vals[target] = ast.literal_eval(value)
    return vals["CONFIG_EXCLUDES"], vals["CONFIG_EXCLUDES_DEFENSIVE"]


def test_deleted_config_templates_stay_gone_and_defensively_excluded():
    excludes, defensive = _stage_lists()
    for name in DELETED:
        assert not (ROOT / "config" / name).exists(), (
            f"config/{name} is back; its live authority is elsewhere")
        assert name in excludes, (
            f"{name} dropped from CONFIG_EXCLUDES; a stray local copy "
            "would ship in the payload")
        assert name in defensive, (
            f"{name} not in CONFIG_EXCLUDES_DEFENSIVE; the excludes "
            "contract test reads it as a silently dead entry")


def test_no_dead_non_defensive_config_excludes():
    excludes, defensive = _stage_lists()
    names = [path.name for path in (ROOT / "config").iterdir()]

    def matches(name, pattern):
        if pattern.startswith("*."):
            return name.endswith(pattern[1:])
        return name == pattern

    dead = [
        pattern for pattern in excludes
        if pattern not in defensive
        and not any(matches(name, pattern) for name in names)
    ]
    assert dead == [], dead
