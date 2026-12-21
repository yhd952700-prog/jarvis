"""python-frontmatter 真替换等价/负测（小众成熟开源线 B 分片 B）。

SKILL.md frontmatter 的分界+解析唯一权威是 python-frontmatter
（MIT，src/common/skill_frontmatter.py 单出口，硬ened YAML handler：
bool 词保字面、锚点别名拒绝）；gateway/skill_import.split_frontmatter
与 integrations/hermes/skill_draft._frontmatter_shape 两处手写分界
循环已删，均委托单出口。

保契约：正常映射/BOM/无 frontmatter/未闭合/空块/非映射/畸形 YAML
的 found 与 shape 语义不变。
刻意差异（fail-closed/治愈）：
- ``...`` 结尾不再认（只认 ``---``，与 Hermes/TS 判定同口径）；
- 锚点别名在 skill_import 面也拒绝（旧 safe_load 放行，别名展开面）；
- ``name: yes`` 保字面 "yes"（旧 safe_load 吞成 True）；
- ``----`` 四横线不认（库默认 ``-{3,}`` 已收紧为恰好三横线）。
"""

from src.common.skill_frontmatter import parse_skill_frontmatter
from src.gateway.skill_import import split_frontmatter
from src.integrations.hermes.skill_draft import _frontmatter_shape


def doc(meta: str, body: str = "Do the thing.") -> str:
    return f"---\n{meta}\n---\n{body}\n"


def test_normal_mapping_both_surfaces():
    text = doc("name: weekly-report\ndescription: 周报做法")
    data, body, found = split_frontmatter(text)
    assert found is True
    assert data == {"name": "weekly-report", "description": "周报做法"}
    assert body == "Do the thing."
    shape = _frontmatter_shape(text)
    assert shape["name"] == {"kind": "scalar", "value": "weekly-report"}
    assert shape["error"] is None


def test_bom_and_body_preserved():
    data, body, found = split_frontmatter("\ufeff" + doc("name: a", "line1\n\nline2"))
    assert found is True and data == {"name": "a"}
    assert body == "line1\n\nline2"


def test_no_frontmatter_and_unclosed():
    for text in ("# Title\n\nbody\n", "---\nname: a\nno closing\n", ""):
        assert split_frontmatter(text)[2] is False
        assert _frontmatter_shape(text) is None
        assert parse_skill_frontmatter(text).status == "none"


def test_empty_block():
    text = "---\n---\nbody\n"
    assert split_frontmatter(text)[2] is False
    shape = _frontmatter_shape(text)
    assert shape["name"] == {"kind": "missing"}
    assert shape["error"] is None


def test_non_mapping_and_bad_yaml_fail_closed():
    for meta in ("- just\n- a list", "name: [unclosed"):
        text = doc(meta)
        assert split_frontmatter(text)[2] is False
        assert _frontmatter_shape(text)["error"]


def test_alias_rejected_both_surfaces():
    text = doc("name: &a weekly\ndescription: *a")
    assert split_frontmatter(text)[2] is False
    assert "aliases" in _frontmatter_shape(text)["error"]


def test_bool_word_slug_kept_literal():
    data, _body, found = split_frontmatter(doc("name: yes\ndescription: d"))
    assert found is True and data["name"] == "yes"


def test_four_dashes_and_dotdotdot_not_recognised():
    assert split_frontmatter("----\nname: a\n----\nbody\n")[2] is False
    assert split_frontmatter("---\nname: a\n...\nbody\n")[2] is False


def test_leading_blank_line_not_frontmatter():
    assert split_frontmatter("\n---\nname: a\n---\nbody\n")[2] is False
