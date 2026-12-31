"""Org snapshot rollback validation: TS sole authority (dual140 A)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.dual_engine import org_snapshot as contract
from src.gateway.org import _validate_snapshot


def _node(**kw):
    base = {"node_id": "n1", "parent_id": "", "kind": "company",
            "name": "Acme", "description": "", "sort_order": 1,
            "created_at": 10.0, "updated_at": 11.0, "created_by": "root"}
    base.update(kw)
    return base


def _asg(**kw):
    base = {"assignment_id": "a1", "node_id": "n1",
            "subject_type": "employee", "subject_id": "e1",
            "subject_agent_id": "", "subject_label": "E", "title": "CEO",
            "is_lead": 1, "is_primary": 0, "reports_to_assignment_id": "",
            "created_at": 10.0, "updated_at": 11.0}
    base.update(kw)
    return base


def _snap(nodes=None, assignments=None):
    return {"nodes": [_node()] if nodes is None else nodes,
            "assignments": [_asg()] if assignments is None else assignments}


def _msg(excinfo):
    return excinfo.value.detail["message"]


def test_contract_methods_and_envelope():
    assert frozenset({"validate_nodes", "validate_assignments"}) \
        == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_valid_snapshot_cleaned():
    nodes, assignments = _validate_snapshot(_snap(
        nodes=[_node(node_id=" n1 ", name=" Acme ", sort_order="2")],
        assignments=[_asg(is_lead="yes")]))
    assert nodes[0]["node_id"] == "n1"
    assert nodes[0]["name"] == "Acme"
    assert nodes[0]["sort_order"] == 2
    assert assignments[0]["is_lead"] == 1


def test_structure_rejections():
    for bad in (None, [], {"nodes": []}, {"nodes": {}, "assignments": []}):
        with pytest.raises(HTTPException) as ei:
            _validate_snapshot(bad)
        assert ei.value.status_code == 422
        assert "结构不合法" in _msg(ei)


def test_node_rejections():
    cases = [
        ([_node(), _node()], "非法节点"),
        ([_node(kind="bogus")], "非法节点"),
        ([_node(kind="Company")], "非法节点"),
        ([_node(name="  ")], "非法节点"),
        ([_node(node_id="")], "非法节点"),
        (["x"], "非法节点"),
        ([_node(sort_order="x")], "时间/排序字段不合法"),
        ([_node(created_at="x")], "时间/排序字段不合法"),
        ([_node(parent_id="ghost")], "指向不存在上级"),
        ([_node(node_id="a", parent_id="b"),
          _node(node_id="b", parent_id="a")], "层级存在环"),
        ([_node(node_id="a", parent_id="a")], "层级存在环"),
    ]
    for nodes, frag in cases:
        with pytest.raises(HTTPException) as ei:
            _validate_snapshot(_snap(nodes=nodes, assignments=[]))
        assert frag in _msg(ei), (nodes, _msg(ei))


def test_assignment_rejections():
    cases = [
        ([_asg(), _asg()], "非法任职记录"),
        ([_asg(node_id="ghost")], "非法任职记录"),
        ([_asg(subject_type="robot")], "非法任职记录"),
        ([_asg(subject_id="")], "非法任职记录"),
        (["x"], "非法任职记录"),
        ([_asg(created_at="x")], "任职时间字段不合法"),
        ([_asg(reports_to_assignment_id="ghost")], "不存在上级的汇报关系"),
    ]
    for assignments, frag in cases:
        with pytest.raises(HTTPException) as ei:
            _validate_snapshot(_snap(assignments=assignments))
        assert frag in _msg(ei), (assignments, _msg(ei))
