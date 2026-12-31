"""ci-check-a24: deep/cyclic JSON shapes refuse, never RecursionError.

36 try blocks around json.dumps/json.loads in src/common caught
only TypeError/ValueError; a 20000-deep dict (encoded ~140KB, well
under the 100KB-1MB size limits) or a cyclic structure raised
RecursionError out of judgement faces (sms/mail/asana/salesforce/
confluence/wordpress/zendesk measured) instead of the documented
ValueError/None/{} refusal. Sibling faces (discord/figma/privacy)
already caught RecursionError. Mail's sensitive-key scan and
json5's finite scan recursed unbounded before any size judgement;
both are now depth-bounded.
"""
import ast
from pathlib import Path

import pytest

COMMON = Path(__file__).resolve().parents[1] / "src" / "common"


def _deep(depth=20000):
    value = {"a": 1}
    for _ in range(depth):
        value = {"a": value}
    return value


def test_json_try_handlers_catch_recursion():
    bad = []
    for path in sorted(COMMON.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Try):
                continue
            calls = [
                ast.unparse(n.func)
                for n in ast.walk(
                    ast.Module(body=node.body, type_ignores=[]))
                if isinstance(n, ast.Call)
            ]
            if not any(c.endswith("json.dumps")
                       or c.endswith("json.loads") for c in calls):
                continue
            for handler in node.handlers:
                if handler.type is None:
                    continue
                names = [n.id for n in ast.walk(handler.type)
                         if isinstance(n, ast.Name)]
                if not any(x in names for x in (
                        "RecursionError", "Exception", "RuntimeError",
                        "BaseException")):
                    bad.append(f"{path.name}:{node.lineno}")
    assert bad == []


def test_deep_shapes_refuse_not_crash():
    from src.common.asana_value import _json_copy as asana_copy
    from src.common.confluence_value import _json_bounded as conf_copy
    from src.common.mail_value import (
        mail_extra_or_raise, mail_json_or_raise)
    from src.common.salesforce_value import sf_fields_or_raise
    from src.common.sms_value import sms_extra_value
    from src.common.wordpress_value import _json_bounded as wp_copy
    from src.common.zendesk_value import _json_bounded as zd_copy

    deep = _deep()
    assert sms_extra_value(deep) == {}
    assert sms_extra_value({"a": 1, "token": "x"}) == {"a": 1}
    for face in (
            lambda: mail_extra_or_raise(deep),
            lambda: mail_json_or_raise(deep, "x"),
            lambda: asana_copy(deep, "x"),
            lambda: sf_fields_or_raise(deep),
            lambda: conf_copy(deep, "x"),
            lambda: wp_copy(deep, "x"),
            lambda: zd_copy(deep, "x")):
        with pytest.raises(ValueError):
            face()
    cyclic = {}
    cyclic["a"] = cyclic
    assert sms_extra_value(cyclic) == {}
    with pytest.raises(ValueError):
        mail_extra_or_raise(cyclic)
    assert mail_extra_or_raise({"a": {"b": 1}}) == {"a": {"b": 1}}
