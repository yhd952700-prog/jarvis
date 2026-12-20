"""技能依赖约束 SpecifierSet 唯一权威差分测试（V5 生态分片1）。

旧面：手写正则只支持 ``>=最低版本``。新面：已锁直接依赖
``packaging.specifiers.SpecifierSet``（PEP 440）判定完整区间，
分享包可声明上界防大版本破坏。契约保持：旧 ``>=`` 语义与落盘串
逐字等价、空约束任意版本、任一侧不可解析返回 None 不猜、
约束内版本严格数字点分门（预发布/``===``/marker 不接受）。
"""

from __future__ import annotations

import inspect

import pytest

import src.gateway.skill_import as skill_import
from src.gateway.skill_import import (
    SkillImportError,
    normalize_dependencies,
    parse_constraint,
    parse_json_manifest,
    version_satisfies,
)


def test_specifierset_is_sole_constraint_authority():
    source = inspect.getsource(skill_import)
    assert "from packaging.specifiers import" in source
    assert "_DEP_CONSTRAINT_RE" not in source
    assert "_DEP_TEXT_RE" not in source


# ---------------------------------------------------------- 旧 >= 等价表
@pytest.mark.parametrize(
    "installed,constraint,expected",
    [
        ("1.2.0", ">=1.0.0", True),
        ("0.9.0", ">=1.0.0", False),
        ("1.0", ">=1.0.0", True),
        ("1.0.0", ">=1.0", True),
        ("1.10.0", ">=1.9.0", True),
        ("", ">=1.0.0", None),
        ("1.0.0", "", True),
        ("1.0.0", ">=banana", None),
        ("1.0a1", ">=1.0.0", None),
    ],
)
def test_legacy_floor_equivalence(installed, constraint, expected):
    assert version_satisfies(installed, constraint) is expected


# ---------------------------------------------------------- 新区间能力
@pytest.mark.parametrize(
    "installed,constraint,expected",
    [
        ("1.5.0", ">=1.2,<2.0", True),
        ("2.0.0", ">=1.2,<2.0", False),
        ("1.1.9", ">=1.2,<2.0", False),
        ("1.4.9", "~=1.4", True),
        ("2.0.0", "~=1.4", False),
        ("1.2.7", "==1.2.*", True),
        ("1.3.0", "==1.2.*", False),
        ("1.5.0", "!=1.5", False),
        ("1.5.1", "!=1.5", True),
        ("3.0", "<2.0", False),
        ("1.0", "<=1.0.0", True),
    ],
)
def test_range_constraints(installed, constraint, expected):
    assert version_satisfies(installed, constraint) is expected


@pytest.mark.parametrize(
    "constraint",
    [
        "===1.0",
        ">=1.0; python_version>'3'",
        ">=1.0a1",
        ">=v1.0",
        "=>1.0",
        ">=1.0,",
        "banana",
        ">=1.0.*",
    ],
)
def test_rejected_constraints(constraint):
    assert parse_constraint(constraint) is None
    assert version_satisfies("1.0.0", constraint) is None


# ---------------------------------------------------------- 声明收敛
def test_normalize_legacy_forms_unchanged():
    assert normalize_dependencies(["基础技能"]) == [
        {"name": "基础技能", "version": ""}
    ]
    assert normalize_dependencies(["基础技能>=1.2.0"]) == [
        {"name": "基础技能", "version": ">=1.2.0"}
    ]
    assert normalize_dependencies(
        [{"name": "基础技能", "version": "1.2.0"}]
    ) == [{"name": "基础技能", "version": ">=1.2.0"}]
    assert normalize_dependencies(
        [{"name": "基础技能", "min_version": "1.2.0"}]
    ) == [{"name": "基础技能", "version": ">=1.2.0"}]


def test_normalize_range_forms():
    rows = normalize_dependencies(["基础技能>=1.2,<2.0"])
    assert rows[0]["name"] == "基础技能"
    assert version_satisfies("1.5", rows[0]["version"]) is True
    assert version_satisfies("2.0", rows[0]["version"]) is False
    rows = normalize_dependencies(
        [{"name": "基础技能", "version": ">=1.2, <2.0"}]
    )
    assert version_satisfies("2.0", rows[0]["version"]) is False


@pytest.mark.parametrize(
    "raw",
    [
        ["基础技能>=abc"],
        ["基础技能<2.0; os_name=='posix'"],
        [{"name": "基础技能", "version": "===1.0"}],
        [{"version": ">=1.0.0"}],
        "不是列表",
    ],
)
def test_normalize_rejects_unparsable(raw):
    with pytest.raises(SkillImportError):
        normalize_dependencies(raw)


def test_manifest_range_dependency_roundtrip():
    spec = parse_json_manifest(
        "skill.json",
        '{"name": "分享技能", "description": "d",'
        ' "dependencies": ["基础技能>=1.2,<2.0"]}',
    )
    assert spec.dependencies[0]["name"] == "基础技能"
    assert version_satisfies("1.9", spec.dependencies[0]["version"]) is True
    assert version_satisfies("2.1", spec.dependencies[0]["version"]) is False
