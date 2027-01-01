"""ci-check-a23: judged params wrappers are the narrow failure authority.

52 judged_*_params faces across 52 modules were identical
wrappers delegating to failure_params_or_none(value) with
default bounds. Aliasing them straight to the wide authority
would expose its keyword-only bounds (max_depth/max_items/
strict/scan_secrets) per slice -- a caller could widen
cleaning or disable secret scanning. They now alias
failure_params_judged, the single narrow (value-only) face in
failure_value. Judged params faces with real extra logic
(strict, typed-fact restore, wider bounds, extra cleaning)
stay as their own functions.
"""
import ast
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1] / "src" / "common"


def _scan():
    aliases = 0
    wrappers = []
    for path in sorted(COMMON.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # lint5 form: private import + assignment re-export
        # keeps identity; count it with the direct alias form.
        private = set()
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module in (
                "src.common.failure_value",
                "failure_value",
            ):
                for alias in node.names:
                    if alias.name == "failure_params_judged":
                        private.add(alias.asname or alias.name)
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
            if (
                isinstance(node, ast.FunctionDef)
                and node.name.startswith("judged_")
                and node.name.endswith("_params")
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
                    if "failure_params_or_none" in names:
                        ret = body[1]
                        if (
                            isinstance(ret, ast.Return)
                            and isinstance(ret.value, ast.Call)
                            and not ret.value.keywords
                        ):
                            wrappers.append(f"{path.name}:{node.name}")
    return aliases, wrappers


def test_no_judged_params_wrapper_copies():
    aliases, wrappers = _scan()
    assert wrappers == []
    assert aliases >= 52


def test_aliases_are_the_narrow_authority():
    import inspect

    from src.common.alert_value import judged_alert_params
    from src.common.failure_value import failure_params_judged
    from src.common.policy_value import judged_policy_params

    assert judged_alert_params is failure_params_judged
    assert judged_policy_params is failure_params_judged
    # Narrow face: no keyword-only bounds exposed per slice.
    assert list(inspect.signature(judged_alert_params).parameters) == [
        "value"
    ]
    assert judged_alert_params(None) == {}
    assert judged_alert_params({"a": 1}) == {"a": 1}
    assert judged_alert_params("bare") is None
    assert judged_alert_params({"api_key": "x", "a": 1}) == {"a": 1}
