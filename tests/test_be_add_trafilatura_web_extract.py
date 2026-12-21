"""后端新增分片C：Trafilatura 网页正文提取真装入契约测试。

Hughes 全部批准、不要自研先：知识库 HTML 入库默认走
src/common/web_extract.py 单出口（Trafilatura Apache-2.0 正文
markdown + 标题/作者/日期元数据），提取失败/过短/超限诚实回落
既有 lxml 全文面并在 metadata 标注 extraction_method，不编造。
只解析已取得的 HTML，不新增抓取面。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

ARTICLE_HTML = """<html><head><title>Site | Deep Sea Mining Report</title>
<meta name="author" content="Jane Doe">
<meta property="article:published_time" content="2026-11-02T10:00:00Z">
</head><body>
<nav><a href="/">Home</a> <a href="/x">Buy now cheap ads NAVNOISE</a></nav>
<header>Subscribe to our newsletter for spam offers HEADERNOISE</header>
<article><h1>Deep Sea Mining Report</h1>
<p>The International Seabed Authority published new rules on Monday covering
polymetallic nodule collection in the Clarion-Clipperton Zone, after a decade
of negotiation among member states and scientific advisers.</p>
<p>Environmental groups warned that sediment plumes could smother deep-sea
corals, while mining firms argued that battery metals are essential for the
energy transition and that impacts can be monitored in real time.</p>
<p>Regulators said the first commercial licences would require independent
observers on every vessel and public release of monitoring data within
ninety days of collection.</p></article>
<aside>Related celebrity gossip and discount coupons ASIDENOISE</aside>
<footer>Copyright spam footer links FOOTERNOISE</footer>
</body></html>"""


def test_article_extraction_denoises_and_carries_metadata():
    from src.knowledge.extractors import extract_document

    doc = extract_document(ARTICLE_HTML.encode("utf-8"), "article.html")
    assert doc.file_type == "html"
    assert doc.metadata["parser"] == "trafilatura"
    assert doc.metadata["extraction_method"] == "trafilatura"
    assert doc.title == "Deep Sea Mining Report"
    assert doc.metadata["author"] == "Jane Doe"
    assert doc.metadata["date"] == "2026-11-02"
    assert "International Seabed Authority" in doc.text
    assert "independent observers" in doc.text
    for noise in ("NAVNOISE", "HEADERNOISE", "ASIDENOISE", "FOOTERNOISE"):
        assert noise not in doc.text, noise


def test_short_document_falls_back_to_fulltext_with_label():
    from src.knowledge.extractors import extract_document

    html = ("<html><head><title>运维手册</title>"
            "<script>var leak = 'SECRET';</script></head>"
            "<body><h1>概览</h1><p>欢迎 &amp; 使用。</p>"
            "<h2>步骤</h2><ul><li>第一步</li><li>第二步</li></ul>"
            "</body></html>")
    doc = extract_document(html.encode("utf-8"), "guide.html")
    assert doc.metadata["parser"] == "lxml-html"
    assert doc.metadata["extraction_method"] == "lxml-fulltext"
    assert doc.metadata["fallback_reason"]
    assert doc.title == "运维手册"
    assert "# 概览" in doc.text
    assert "## 步骤" in doc.text
    assert "SECRET" not in doc.text


def test_web_extract_unit_contract_and_limits():
    from src.common.web_extract import extract_web_article

    result = extract_web_article(ARTICLE_HTML)
    assert result.method == "trafilatura"
    assert result.title == "Deep Sea Mining Report"
    assert result.author == "Jane Doe"
    assert result.date == "2026-11-02"
    assert "NAVNOISE" not in result.text

    # 超限输入不进 Trafilatura，诚实回落全文面并标注原因（防解析炸弹）。
    limited = extract_web_article(ARTICLE_HTML, max_input_chars=64)
    assert limited.method == "lxml-fulltext"
    assert limited.fallback_reason == "input_too_large"
    assert "International Seabed Authority" in limited.text

    # 空输入返回空文本（调用方按既有契约判空文档），不编造正文。
    empty = extract_web_article("   ")
    assert empty.text == ""
    assert empty.method == "lxml-fulltext"

    with pytest.raises(ValueError):
        extract_web_article(b"<p>bytes not str</p>")  # type: ignore[arg-type]


def test_missing_trafilatura_falls_back_not_fabricates(monkeypatch):
    import builtins

    from src.common.web_extract import extract_web_article

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "trafilatura" or name.startswith("trafilatura."):
            raise ImportError("no trafilatura")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    result = extract_web_article(ARTICLE_HTML)
    assert result.method == "lxml-fulltext"
    assert result.fallback_reason == "trafilatura_unavailable"
    assert "International Seabed Authority" in result.text
    assert result.author is None


def test_email_html_body_uses_single_html_authority():
    """邮件 HTML 正文收敛到 html_text 单出口（旧手写解析器已删）。"""
    from src.knowledge.extractors import extract_document

    eml = (
        "From: a@example.com\r\nSubject: Weekly report\r\n"
        "MIME-Version: 1.0\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
        "<html><body><h1>Weekly</h1><p>Revenue grew.</p>"
        "<script>SECRET</script></body></html>"
    ).encode("utf-8")
    doc = extract_document(eml, "mail.eml")
    assert "Revenue grew." in doc.text
    assert "SECRET" not in doc.text
    extractors = (ROOT / "src/knowledge/extractors.py").read_text(
        encoding="utf-8")
    assert "_HtmlTextParser" not in extractors


def test_knowledge_status_reports_web_extract_tier():
    from src.common.web_extract import web_extract_status

    status = web_extract_status()
    assert status["engine"] == "trafilatura"
    assert status["enabled"] is True
    assert status["fallback"] == "lxml-fulltext"
    documents = (ROOT / "src/knowledge/documents.py").read_text(
        encoding="utf-8")
    assert '"web_extract"' in documents


def test_frontend_consumes_web_extract_tier_single_channel():
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 既有 knowledgeStatus 单通道恰好一处宿主调用，不新增 adapter。
    assert page.count("A.knowledgeStatus()") == 1
    for label in ("网页正文提取已启用", "回落全文", "web_extract"):
        assert label in page, label
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_dependency_declared_and_registered():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"trafilatura>=' in pyproject
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    for name in ("trafilatura", "courlan", "htmldate", "dateparser"):
        assert f"- name: {name}" in registry, name
    outlet = (ROOT / "src/common/web_extract.py").read_text(encoding="utf-8")
    assert "import trafilatura" in outlet
    # 只解析已取得 HTML：单出口不新增抓取面。
    for fetch in ("fetch_url", "requests.", "urllib.request", "httpx"):
        assert fetch not in outlet, fetch
