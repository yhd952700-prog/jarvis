"""Guard: installed-version probe has one authority
(ci-guard-value-cluster27).

Per-preset status faces each copied the find_spec +
importlib.metadata version probe; they must delegate to
``policy_value.installed_version_or_none`` only, with the
distribution/module names verbatim, and never re-copy the
probe body.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

# face module -> (distribution, module or None)
FACES = {
    "browser_use_status": ("browser-use", "browser_use"),
    "crawl4ai_status": ("crawl4ai", "crawl4ai"),
    "deepeval_status": ("deepeval", "deepeval"),
    "funasr_status": ("funasr", "funasr"),
    "lightrag_status": ("lightrag-hku", "lightrag"),
    "litellm_status": ("litellm", "litellm"),
    "paddleocr_status": ("paddleocr", "paddleocr"),
    "ragflow_status": ("ragflow", "ragflow"),
    "agent_reach_status": ("agent-reach", None),
    "horizon_status": ("horizon", None),
    "ortools_status": ("ortools", None),
    "vllm_status": ("vllm", None),
}


def _tree(name):
    return ast.parse((COMMON / f"{name}.py").read_text(
        encoding="utf-8"))


def test_faces_delegate_only():
    for name, (dist, module) in FACES.items():
        tree = _tree(name)
        calls = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)
                 and n.func.id == "installed_version_or_none"]
        assert len(calls) == 1, name
        args = [a.value for a in calls[0].args]
        expect = [dist] if module is None else [dist, module]
        assert args == expect, (name, args)
        # no re-copied probe body in code (docstrings excluded)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert node.attr not in (
                    "find_spec", "PackageNotFoundError"), name
            if isinstance(node, ast.ImportFrom):
                assert node.module != "importlib", name
            if isinstance(node, ast.Import):
                assert all(a.name != "importlib.util"
                           for a in node.names), name


def test_authority_behavior():
    from src.common.policy_value import installed_version_or_none

    # absent distribution reads None, never raises
    assert installed_version_or_none(
        "jarvis-no-such-distribution-xyz") is None
    # module guard: absent spec reads None before metadata
    assert installed_version_or_none(
        "pytest", "jarvis_no_such_module_xyz") is None
    # present distribution + present module reads its version
    version = installed_version_or_none("pytest", "pytest")
    assert isinstance(version, str) and version
    # metadata-only form agrees
    assert installed_version_or_none("pytest") == version
