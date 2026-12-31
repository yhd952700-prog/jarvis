"""other-cluster-a16 guard: port/status/bool/dict copies one authority.

7 port faces, 5 HTTP-status faces, 6 bool read faces, 5 nested-dict
faces and 3 dict-copy faces each copied the same body; any copy
drifting (range, "false" string, exact-type) made slices disagree
on the same input. Faces now alias policy_value/crm_value.
"""
import ast
import importlib
from pathlib import Path

from src.common.crm_value import (
    bool_or_default, dict_copy_value, nested_dict_value,
)
from src.common.policy_value import http_status_or_none, port_or_none

ROOT = Path(__file__).resolve().parents[1]
FACES = [
    ("device_value", "lan_port_or_none", port_or_none),
    ("dual_engine_value", "clean_port", port_or_none),
    ("rollback_value", "judged_port", port_or_none),
    ("show_value", "judged_port", port_or_none),
    ("shutdown_value", "port_or_none", port_or_none),
    ("stop_value", "port_or_none", port_or_none),
    ("web_value", "port_or_none", port_or_none),
    ("browser_value", "http_status_or_none", http_status_or_none),
    ("integration_value", "status_code_or_none", http_status_or_none),
    ("metrics_value", "status_code_or_none", http_status_or_none),
    ("oauth_value", "status_or_none", http_status_or_none),
    ("registry_value", "http_status_or_none", http_status_or_none),
    ("airtable_value", "airtable_bool_value", bool_or_default),
    ("asana_value", "asana_bool_value", bool_or_default),
    ("box_value", "box_bool_value", bool_or_default),
    ("dropbox_value", "dbx_bool_value", bool_or_default),
    ("notion_value", "ntn_bool_value", bool_or_default),
    ("slack_value", "slk_bool_value", bool_or_default),
    ("clickup_value", "clickup_dict_value", nested_dict_value),
    ("figma_value", "figma_dict_value", nested_dict_value),
    ("gitlab_value", "gitlab_dict_value", nested_dict_value),
    ("pagerduty_value", "pagerduty_dict_value", nested_dict_value),
    ("trello_value", "trello_dict_value", nested_dict_value),
    ("airtable_value", "airtable_dict_value", dict_copy_value),
    ("asana_value", "asana_dict_value", dict_copy_value),
    ("notion_value", "ntn_dict_value", dict_copy_value),
]


def test_faces_alias_sole_authority_no_copy_def():
    for module, name, authority in FACES:
        tree = ast.parse(
            (ROOT / "src/common" / (module + ".py")).read_text())
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef)]
        assert name not in defs, (module, name)
        face = getattr(importlib.import_module("src.common." + module),
                       name)
        assert face is authority, (module, name)


def test_authority_behavior():
    assert port_or_none(1) == 1 and port_or_none(65535) == 65535
    for bad in (0, 65536, True, "80", 80.0, None, []):
        assert port_or_none(bad) is None
    assert http_status_or_none(200) == 200
    for bad in (99, 600, True, "200", None):
        assert http_status_or_none(bad) is None
    assert bool_or_default(True) is True
    assert bool_or_default("false") is False
    assert bool_or_default(None) is False
    assert bool_or_default(None, True) is True
    assert nested_dict_value({"a": {"b": 1}}, "a") == {"b": 1}
    assert nested_dict_value({"a": 1}, "a") == {}
    assert nested_dict_value("x", "a") == {}
    src = {"a": {"b": 1}}
    copied = dict_copy_value(src)
    assert copied == src and copied is not src
    assert dict_copy_value([1]) == {}
