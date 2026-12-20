"""jsonpointer 点号路径遍历唯一权威等价/负测（全球扩展第十四批分片 B）。

旧面三处手写 split(".") 遍历：pipelines FileSource/APISource
dict-only、workflow resolve_field dict+list/tuple。探针实测旧契约
后收紧：索引只认 RFC 6901 规范形（-1/+1/01/空格索引 fail-closed
按缺失），其余逐值等价（含空段字面键 vs 跳过两套语义、present
None 与缺失区分、str/bytes 不遍历）。
"""

from __future__ import annotations

import pytest

from src.common.dot_path import MISSING, resolve_dot_path
from src.pipelines.sources import APISource, FileSource
from src.workflow.definition import resolve_field


def _file(path, data):
    src = FileSource.__new__(FileSource)
    src.json_path = path
    return src._extract_json_data(data)


def _api(path, data):
    src = APISource.__new__(APISource)
    src.data_key = path
    return src._extract_records(data)


# --- 单出口：pipelines dict-only 语义（默认） ---


@pytest.mark.parametrize(
    "path,data,expected",
    [
        ("data.items", {"data": {"items": [1, 2]}}, [1, 2]),
        ("data", {"data": {"x": 1}}, {"x": 1}),
        ("a..b", {"a": {"": {"b": 3}}}, 3),  # 空段是字面 "" 键
        (".a", {"": {"a": 4}}, 4),
        ("a.", {"a": {"": 5}}, 5),
        ("", {"": 6}, 6),
        ("a/b.c~d", {"a/b": {"c~d": 7}}, 7),  # / ~ 字面键不被指针语法吞
        ("a.0", {"a": {"0": "s"}}, "s"),  # dict 数字键按字符串查
        ("a.b", {"a": {"b": None}}, None),  # present None 不是缺失
    ],
)
def test_dot_path_dict_only_equivalence(path, data, expected):
    assert resolve_dot_path(data, path) == expected


@pytest.mark.parametrize(
    "path,data",
    [
        ("data.0", {"data": [9]}),  # dict-only：list 不遍历
        ("a.0", {"a": "xyz"}),  # str 不遍历
        ("a.0", {"a": b"xyz"}),  # bytes 不遍历（裸 jsonpointer 会回 int）
        ("a.x", {"a": {}}),
        ("a.b.c", {"a": {"b": 2}}),
        ("a.b", {"a": None}),
        ("missing", {}),
        ("0", {0: "x"}),  # int 键不冒充字符串键
    ],
)
def test_dot_path_dict_only_missing(path, data):
    assert resolve_dot_path(data, path) is MISSING


# --- 单出口：workflow 语义（allow_sequence + skip_empty） ---


def _wf(document, path):
    return resolve_dot_path(
        document, path, allow_sequence=True, skip_empty=True
    )


@pytest.mark.parametrize(
    "path,expected",
    [
        ("steps.approve.outcome", "ok"),
        ("items.1", 20),
        ("items.0", 10),
        ("t.0", 7),
        (".steps..approve.", {"outcome": "ok"}),  # 空段跳过
        ("a/b.c~d", 7),
    ],
)
def test_dot_path_workflow_equivalence(path, expected):
    ctx = {
        "steps": {"approve": {"outcome": "ok"}},
        "items": [10, 20],
        "t": (7, 8),
        "a/b": {"c~d": 7},
    }
    assert _wf(ctx, path) == expected


def test_dot_path_workflow_empty_path_returns_document():
    ctx = {"a": 1}
    assert _wf(ctx, "") is ctx
    assert _wf(ctx, "...") is ctx


@pytest.mark.parametrize(
    "path",
    [
        "items.-1",  # 旧 int() 放行负索引；RFC 6901 规范形收紧
        "items.+1",
        "items.01",
        "items. 1",
        "items.-",  # EndOfList 不是取值
        "items.9",
        "items.x",
        "s.0",
        "b.0",
        "n.x",
        "missing.x",
    ],
)
def test_dot_path_workflow_missing_fail_closed(path):
    ctx = {"items": [10, 20], "s": "xyz", "b": b"xy", "n": None}
    assert _wf(ctx, path) is MISSING


# --- 调用方契约保持 ---


def test_file_source_contract():
    assert _file("data.items", {"data": {"items": [1, 2]}}) == [1, 2]
    assert _file("data.0", {"data": [9]}) == []
    assert _file("a.b", {"a": {"b": None}}) == [None]
    assert _file("a.x", {"a": {}}) == []
    assert _file(None, [1, 2]) == [1, 2]
    assert _file(None, {"x": 1}) == [{"x": 1}]


def test_api_source_contract():
    assert _api("data.items", {"data": {"items": [{"x": 1}, 2]}}) == [
        {"x": 1},
        {"value": 2},
    ]
    assert _api("data", {"data": None}) == []
    assert _api("data", {"data": 5}) == []
    assert _api("data.0", {"data": [9]}) == []
    assert _api(None, [{"x": 1}]) == [{"x": 1}]


def test_resolve_field_contract():
    ctx = {"steps": {"approve": {"outcome": "ok"}}, "items": [10, 20]}
    assert resolve_field(ctx, "steps.approve.outcome") == "ok"
    assert resolve_field(ctx, "items.1") == 20
    assert resolve_field(ctx, "items.-1") is None  # 收紧：不成立不默认成功
    assert resolve_field(ctx, "missing.x") is None
    assert resolve_field(ctx, "") is ctx
    assert resolve_field(ctx, None) is ctx
