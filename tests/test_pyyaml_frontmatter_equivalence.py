"""PyYAML frontmatter 真替换等价/负测（全球扩展第九批分片 A）。

parse_skill_markdown 的 frontmatter 解析唯一权威是 PyYAML（yaml.safe_load
语义，pyyaml 已直接声明、锁 6.0.3、oss-registry used:yes），与
gateway/skill_import.split_frontmatter 同一 YAML 权威；手写逐行
partition(":") 解析已删。保契约：空/超长/无 frontmatter/未闭合/ slug
门/description 必填与长度门/body 非空及错误文案。

与旧手写解析的差异是刻意的：
- 拓宽（旧误拒/误读 -> 正确接受）：多行折叠/字面 description、带引号
  值内含冒号与井号、yes/no/on/off/true/false 作 slug 名不被 YAML 1.1
  bool 解析吞掉、数字 slug 名。
- 收紧（旧误收 -> 拒绝，fail-closed）：畸形 YAML（未闭合引号/坏缩进）、
  frontmatter 非映射、description 为列表/映射/null、锚点别名展开
  （alias expansion 面，旧手写解析天然免疫、YAML 须显式拒绝）。
"""

import pytest

from src.integrations.hermes.skill_draft import parse_skill_markdown


def doc(meta: str, body: str = "Do the thing step by step.") -> str:
    return f"---\n{meta}\n---\n{body}\n"


# --- 保契约：旧手写解析接受且语义不变 ---
@pytest.mark.parametrize(
    "meta,expected",
    [
        ("name: weekly-report\ndescription: 周报做法",
         ("weekly-report", "周报做法")),
        ("name: a\ndescription: x", ("a", "x")),
        ("NAME: Upper-Key\ndescription: d", None),  # slug 门拒绝大写
        ("Name: mixed-key\nDescription: d", ("mixed-key", "d")),
        ("name: 'quoted-name'\ndescription: 'quoted desc'",
         ("quoted-name", "quoted desc")),
        ('name: "dq-name"\ndescription: "dq desc"', ("dq-name", "dq desc")),
        ('name: colon-desc\ndescription: "time: 10:30 daily"',
         ("colon-desc", "time: 10:30 daily")),
        ("name: extra-keys\ndescription: d\nversion: 3\ntags: [a, b]",
         ("extra-keys", "d")),
        ("name: dup\ndescription: first\ndescription: second",
         ("dup", "second")),
    ],
)
def test_preserved_contract(meta, expected):
    if expected is None:
        with pytest.raises(ValueError, match="lowercase slug"):
            parse_skill_markdown(doc(meta))
    else:
        name, description, body = parse_skill_markdown(doc(meta))
        assert (name, description) == expected
        assert body == "Do the thing step by step."


# --- 拓宽：YAML 权威正确处理、旧手写误读/误拒 ---
@pytest.mark.parametrize(
    "meta,expected",
    [
        # YAML 1.1 bool 词作 slug 名：旧手写按字面接受，safe_load 默认
        # 会吞成 bool，须保字面
        ("name: yes\ndescription: d", ("yes", "d")),
        ("name: no\ndescription: d", ("no", "d")),
        ("name: on\ndescription: d", ("on", "d")),
        ("name: true\ndescription: d", ("true", "d")),
        # 数字 slug 名
        ("name: 123\ndescription: d", ("123", "d")),
        # 引号内井号不是注释
        ('name: hash\ndescription: "use #tag daily"',
         ("hash", "use #tag daily")),
        # 多行折叠 description
        ("name: folded\ndescription: >\n  first line\n  second line",
         ("folded", "first line second line")),
        # 多行字面 description
        ("name: literal\ndescription: |\n  line one\n  line two",
         ("literal", "line one\nline two")),
    ],
)
def test_yaml_widening(meta, expected):
    name, description, _ = parse_skill_markdown(doc(meta))
    assert (name, description) == expected


# --- 收紧：旧手写误收、YAML 权威 fail-closed 拒绝 ---
@pytest.mark.parametrize(
    "meta",
    [
        'name: bad-quote\ndescription: "unclosed',
        # 未加引号的冒号+空格不是合法 YAML plain scalar（须加引号）
        "name: colon-desc\ndescription: time: 10:30 daily",
        "name: bad-indent\ndescription: d\n  stray: indent",
        "- just\n- a\n- list",
        "name: list-desc\ndescription: [a, b]",
        "name: map-desc\ndescription: {a: b}",
        "name: null-desc\ndescription: null",
        "name: tilde-desc\ndescription: ~",
        # 锚点别名展开：拒绝，不给 alias expansion 留面
        "name: alias\ndescription: &a hello\nother: *a",
        "name: &a aliased-name\ndescription: *a",
    ],
)
def test_yaml_tightening_rejects(meta):
    with pytest.raises(ValueError):
        parse_skill_markdown(doc(meta))


# --- 既有门与文案不变 ---
@pytest.mark.parametrize(
    "text,match",
    [
        ("", "skill document is empty"),
        ("   \n", "skill document is empty"),
        ("name: x\ndescription: d\n---\nbody",
         "must start with --- frontmatter"),
        ("---\nname: x\ndescription: d\nbody without close",
         "frontmatter is not closed"),
        (doc("description: d"), "lowercase slug"),
        (doc("name: Bad_Name\ndescription: d"), "lowercase slug"),
        (doc("name: ok-name"), "description is required"),
        (doc("name: ok-name\ndescription: " + "x" * 1025),
         "description exceeds"),
        (doc("name: ok-name\ndescription: d", body=""), "skill body is empty"),
    ],
)
def test_gates_unchanged(text, match):
    with pytest.raises(ValueError, match=match):
        parse_skill_markdown(text)


def test_skill_learn_generator_roundtrip():
    """生产方 skill_learn 生成的草稿必须能过 YAML 权威校验。

    标题含冒号/井号时旧生成器写未加引号 description，手写解析能过、
    YAML 权威会拒——生成方须写合法 YAML（引号），不得让真替换打断
    自我学习草稿链。
    """
    from src.ai.skill_learn import build_skill_draft

    draft = build_skill_draft(
        task_title="周报: 汇总 #数据",
        result_text="先汇总数据\n再写结论",
        role="队员",
    )
    name, description, _ = parse_skill_markdown(draft["content"])
    assert name.startswith("learned-")
    assert "周报: 汇总 #数据" in description


def test_authority_pin():
    """唯一权威钉：skill_draft 委托 python-frontmatter 单出口，不得手写解析。"""
    import pathlib

    src = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src/integrations/hermes/skill_draft.py"
    ).read_text(encoding="utf-8")
    assert "src.common.skill_frontmatter" in src
    assert "import yaml" not in src
    assert 'partition(":")' not in src
    common = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src/common/skill_frontmatter.py"
    ).read_text(encoding="utf-8")
    assert "from frontmatter.default_handlers import YAMLHandler" in common
