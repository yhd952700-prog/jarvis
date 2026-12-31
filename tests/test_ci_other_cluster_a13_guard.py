"""ci-other-cluster-a13: safe_attr single authority.

The explosive-property attribute read was copied into nine modules
(plus windows_value.safe_attr); a copy drifting (default, exception
shape) would judge the same forged object differently per slice.
All faces now alias ``src.common.policy_value.safe_attr``;
threat_value keeps its stronger object.__getattribute__ variant.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
ALIAS_FILES = [
    "ai/distill_finetune.py",
    "automation/windows_observer.py",
    "common/human_value.py",
    "common/rpc_value.py",
    "common/voice_shape_value.py",
    "common/workflow_value.py",
    "gateway/lan_access.py",
    "gateway/owner.py",
]


def test_safe_attr_single_authority():
    defs = {}
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in (
                    "safe_attr", "_safe_attr"):
                defs.setdefault(node.name, []).append(
                    str(path.relative_to(SRC)))
    assert defs == {
        "safe_attr": ["common/policy_value.py"],
        "_safe_attr": ["common/threat_value.py"],
    }, defs
    for rel in ALIAS_FILES:
        src = (SRC / rel).read_text(encoding="utf-8")
        assert "safe_attr as _safe_attr" in src, rel
    windows = (SRC / "common/windows_value.py").read_text(
        encoding="utf-8")
    assert "from .policy_value import safe_attr" in windows
    threat = (SRC / "common/threat_value.py").read_text(
        encoding="utf-8")
    assert "object.__getattribute__" in threat


def test_safe_attr_behavior():
    from src.common.policy_value import safe_attr
    from src.common.windows_value import safe_attr as windows_safe
    from src.common.human_value import _safe_attr as human_safe

    assert windows_safe is safe_attr
    assert human_safe is safe_attr

    class Explosive:
        @property
        def boom(self):
            raise RuntimeError("secret-hook-text")

    class Plain:
        name = "alice"

    assert safe_attr(Plain(), "name") == "alice"
    assert safe_attr(Plain(), "missing") is None
    assert safe_attr(Explosive(), "boom") is None
    assert safe_attr(None, "name") is None
