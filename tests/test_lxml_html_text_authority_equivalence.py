"""lxml.html HTML 文本提取唯一权威等价/负测（全球扩展第二十七批分片 A）。

旧面 knowledge/extractors 手写 ``_HtmlTextParser``（stdlib html.parser
回调状态机）。探针实测旧缺陷：标题自动闭合丢层级（h1 后接 h2 时
Alpha 无 ``#``）、svg title 与正文晚 title 劫持文档标题、多 title
后者胜、select option 与 dl dt/dd 粘连、li>p 孤 ``-`` 块、单元格内
标题与正文粘连、iframe fallback 文本泄漏。

新单出口 ``src.common.html_text``：HTML 解析归 lxml.html（BSD-3-Clause，
锁 6.1.3，pyproject 直接声明 lxml>=6.0.0 已在位，XML 面第十七批 A
已用），外壳只做产品契约（标题 markdown ``#`` 行、列表 ``- ``、表格
``| a | b |``、script/style/noscript/template/iframe 跳过、文档标题
只认 head 首个 title、非 str/超深嵌套 typed error fail-closed、lxml
缺失不回落手写）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.html_text import HtmlTextError, extract_html_text

ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 等价面：旧契约逐字保持
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("html,title,text", [
    # 既有导入契约（tests/knowledge/test_document_import 同款文档）
    ("<html><head><title>运维手册</title><script>var leak = 'SECRET';</script></head>"
     "<body><h1>概览</h1><p>欢迎 &amp; 使用。</p>"
     "<h2>步骤</h2><ul><li>第一步</li><li>第二步</li></ul></body></html>",
     "运维手册", "# 概览\n\n欢迎 & 使用。\n\n## 步骤\n\n- 第一步\n\n- 第二步"),
    ("<p>one<p>two", None, "one\n\ntwo"),
    ("<p>para<div>block</div>tail", None, "para\n\nblock\n\ntail"),
    ("<ul><li>one<li>two<ul><li>sub</li></ul><li>three</ul>",
     None, "- one\n\n- two\n\n- sub\n\n- three"),
    ("<table><tr><td>a<td>b<tr><td>c<td>d</table>",
     None, "| a | b |\n\n| c | d |"),
    ("<table><caption>Cap</caption><tr><td>c</td></tr></table>",
     None, "Cap\n\n| c |"),
    ("<table>stray<tr><td>cell</td></tr>tail</table><p>after</p>",
     None, "stray\n\n| cell |\n\ntail\n\nafter"),
    ("<noscript><p>fallback</p></noscript><p>real</p>", None, "real"),
    ("<template><p>tpl</p></template><p>real</p>", None, "real"),
    ("<style>.x{}</style><p>real</p>", None, "real"),
    ("<p>before</p><script>var x=1;<p>after</p>", None, "before"),
    ("<p>fish &amp chips &copy; &#x4e2d; &unknown;</p>",
     None, "fish & chips © 中 &unknown;"),
    ("<p>a</p><!-- comment <p>hidden</p> --><p>b</p>", None, "a\n\nb"),
    ("<h1>line<br>two</h1>", None, "# line two"),
    ("<p>before <img alt='alt text'> after</p>", None, "before after"),
    ("<p>see <a href='https://x.example'>link text</a> end</p>",
     None, "see link text end"),
    ("<html><head><title>A &amp; B</title></head><body><p>x</p></body></html>",
     "A & B", "x"),
    ("<html><head><title>a<b>c</title></head><body><p>x</p></body></html>",
     "a<b>c", "x"),
    ("<textarea>a<b>c</textarea><p>body</p>", None, "a<b>c\n\nbody"),
    ("<math><mi>x</mi><mo>+</mo><mn>1</mn></math><p>body</p>",
     None, "x+1\n\nbody"),
    ("plain text only", None, "plain text only"),
    ("", None, ""),
    ("   \n  ", None, ""),
    ("<html><body></body></html>", None, ""),
])
def test_equivalence(html, title, text):
    result = extract_html_text(html)
    assert result.title == title
    assert result.text == text


# ---------------------------------------------------------------------------
# 旧缺陷面：新出口必须纠正
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("html,title,text", [
    # 标题自动闭合：h1 层级不丢
    ("<h1>Alpha<h2>Beta</h2><p>body</p>", None, "# Alpha\n\n## Beta\n\nbody"),
    # svg title 不劫持文档标题、也不进正文
    ("<svg><title>icon</title><text>label</text></svg><p>body</p>",
     None, "label\n\nbody"),
    # 正文晚 title 不劫持文档标题、也不进正文
    ("<p>x</p><title>Late</title><p>y</p>", None, "x\n\ny"),
    # 多 title 首个胜
    ("<html><head><title>First</title><title>Second</title></head>"
     "<body><p>x</p></body></html>", "First", "x"),
    # select option 不粘连
    ("<select><option>One<option>Two</select><p>body</p>",
     None, "One\n\nTwo\n\nbody"),
    # dl dt/dd 不粘连
    ("<dl><dt>Term<dd>Def<dt>Term2<dd>Def2</dl>",
     None, "Term\n\nDef\n\nTerm2\n\nDef2"),
    # li>p 无孤 '-' 块
    ("<ul><li><p>para</p>tail</li><li>two</li></ul>",
     None, "- para tail\n\n- two"),
    # 单元格内标题与正文不粘连
    ("<table><tr><td><h2>H</h2>cell</td></tr></table>",
     None, "| H cell |"),
    # iframe fallback 不泄漏
    ("<iframe srcdoc='<p>inner</p>'>fallback</iframe><p>body</p>",
     None, "body"),
    # li 内标题保留层级、无孤 '-'
    ("<ul><li><h3>Head</h3>text</li></ul>", None, "### Head\n\n- text"),
])
def test_old_defects_fixed(html, title, text):
    result = extract_html_text(html)
    assert result.title == title
    assert result.text == text


# ---------------------------------------------------------------------------
# 负测：fail-closed
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [None, 123, b"<p>x</p>", ["<p>x</p>"], object()])
def test_non_str_rejected(bad):
    with pytest.raises(HtmlTextError):
        extract_html_text(bad)


def test_excessive_depth_rejected_not_truncated():
    # libxml2 深度上限会静默截断正文；必须 fail-closed 而非丢内容入库。
    html = "<div>" * 2000 + "deep" + "</div>" * 2000
    with pytest.raises(HtmlTextError):
        extract_html_text(html)


def test_missing_lxml_fails_closed(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "lxml" or name.startswith("lxml."):
            raise ImportError("no lxml")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(HtmlTextError):
        extract_html_text("<p>x</p>")


def test_single_authority_no_hand_parser_left():
    extractors = (ROOT / "src/knowledge/extractors.py").read_text(encoding="utf-8")
    assert "_HtmlTextParser" not in extractors
    assert "html.parser" not in extractors
    assert "from src.common.html_text import" in extractors
    outlet = (ROOT / "src/common/html_text.py").read_text(encoding="utf-8")
    assert "from lxml import html" in outlet
