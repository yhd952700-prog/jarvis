"""ci-check-a22: judged method/space wrappers are the failure authority.

143 judged_*_method / judged_*_space faces across 78 modules were
identical two-line wrappers lazily importing and delegating to
failure_value.failure_method_or_none / failure_space_or_none. Any
copy drifting (bounds, shadow shapes, exact-type) would judge the
same input differently per slice. They are now direct aliases of
the single authority; judged_*_params wrappers stay (the authority
takes extra keyword-only bounds the wrappers do not expose).
"""
import ast
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1] / "src" / "common"
AUTHORITIES = {"failure_method_or_none", "failure_space_or_none"}


def _scan():
    aliases = 0
    wrappers = []
    for path in sorted(COMMON.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # lint5 form: private import + assignment re-export
        # (judged_x = _failure_method_or_none) keeps identity;
        # count it alongside the direct import-alias form.
        private = {}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module in (
                "src.common.failure_value",
                "failure_value",
            ):
                for alias in node.names:
                    if alias.name in AUTHORITIES:
                        private[alias.asname or alias.name] = alias.name
                        if (alias.asname or "").startswith("judged_"):
                            aliases += 1
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id.startswith("judged_")
                and isinstance(node.value, ast.Name)
                and node.value.id in private
            ):
                aliases += 1
            if isinstance(node, ast.FunctionDef) and node.name.startswith(
                "judged_"
            ):
                body = node.body
                if (
                    body
                    and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)
                ):
                    body = body[1:]
                if len(body) == 2 and isinstance(body[0], ast.ImportFrom):
                    names = {a.name for a in body[0].names}
                    if names & AUTHORITIES:
                        wrappers.append(f"{path.name}:{node.name}")
    return aliases, wrappers


def test_no_judged_method_space_wrapper_copies():
    aliases, wrappers = _scan()
    assert wrappers == []
    assert aliases >= 143


def test_aliases_are_the_single_authority():
    from src.common.alert_value import judged_alert_method, judged_alert_space
    from src.common.failure_value import (
        failure_method_or_none,
        failure_space_or_none,
    )
    from src.common.policy_value import judged_policy_method

    assert judged_alert_method is failure_method_or_none
    assert judged_alert_space is failure_space_or_none
    assert judged_policy_method is failure_method_or_none
    assert judged_alert_method("get", ["get", "post"]) == "get"
    assert judged_alert_method("evil", ["get"]) is None
    assert judged_alert_space("space-1") == "space-1"
    assert judged_alert_space("bad space") is None
    assert judged_alert_space(None) is None
