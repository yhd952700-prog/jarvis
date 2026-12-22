"""Org template validation: TS sole authority (dual142 A)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.dual_engine import org_template as contract
from src.gateway.org_templates import (
    _clean_name,
    _clean_text,
    _validate_payload,
)


def _node(**kw):
    base = {"key": "root", "name": "Acme", "kind": "company",
            "description": "", "children": []}
    base.update(kw)
    return base


def _payload(root=None, **template_kw):
    template = {"key": "t1", "name": "Starter", "industry": "tech",
                "description": "desc", "version": 2, "sort": 5,
                "root": _node() if root is None else root}
    template.update(template_kw)
    return {"kind": "jarvis.org.template", "schema_version": 1,
            "template": template}


def _msg(excinfo):
    return excinfo.value.detail["message"]


def test_contract_methods_and_envelope():
    assert frozenset({"validate_payload", "validate_name",
                      "validate_text"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_valid_payload_canonical():
    root = _node(children=[_node(key="dept", name=" Dept ",
                                 kind="department")])
    out = _validate_payload(_payload(root=root))
    assert out["kind"] == "jarvis.org.template"
    assert out["schema_version"] == 1
    assert out["template"]["version"] == 2
    assert out["template"]["root"]["children"][0]["name"] == " Dept "


def test_payload_rejections():
    cases = [
        (None, "模板必须是 JSON 对象"),
        ({"kind": "x", "schema_version": 1, "template": {}},
         "模板 kind 必须是"),
        ({"kind": "jarvis.org.template", "template": {}},
         "模板缺少 schema_version"),
        ({"kind": "jarvis.org.template", "schema_version": 2,
          "template": {}}, "只支持 schema_version=1"),
        ({"kind": "jarvis.org.template", "schema_version": 1},
         "模板缺少 template 对象"),
        (_payload(name="  "), "模板名称不合法"),
        (_payload(root="x"), "模板缺少 root 节点"),
    ]
    for payload, frag in cases:
        with pytest.raises(HTTPException) as ei:
            _validate_payload(payload)
        assert ei.value.status_code == 422
        assert frag in _msg(ei)


def test_node_rejections():
    cases = [
        (_node(key="bad key!"), "key 只能包含"),
        (_node(children=[_node()]), "key「root」重复"),
        (_node(children=[
            _node(key="a", name="Sales", kind="department"),
            _node(key="b", name="sales", kind="department")]),
         "重名节点"),
        (_node(kind="Company"), "节点类型「Company」不支持"),
        (_node(children="x"), "children 必须是数组"),
        (_node(name="bad\x01name"), "控制字符"),
        (_node(description="x" * 2001), "节点说明超过 2000"),
    ]
    for root, frag in cases:
        with pytest.raises(HTTPException) as ei:
            _validate_payload(_payload(root=root))
        assert frag in _msg(ei)


def test_clean_name_and_text_adapters():
    assert _clean_name(" Acme ", "模板名称") == " Acme "
    assert _clean_text(" hi ", "行业", 80) == "hi"
    with pytest.raises(HTTPException) as ei:
        _clean_name("a\nb", "模板名称")
    assert "换行或制表符" in _msg(ei)
    with pytest.raises(HTTPException) as ei:
        _clean_text("x" * 81, "行业", 80)
    assert "行业超过 80" in _msg(ei)
