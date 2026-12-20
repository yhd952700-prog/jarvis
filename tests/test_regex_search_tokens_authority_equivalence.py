"""regex 检索分词唯一权威等价/负测（全球扩展第二十三批分片 A）。

旧面：knowledge/text.py 手写 ``_CJK_RE``/``_WORD_RE``/``_TOKEN_RE``
与 conversation_store.py 手写 ``_CJK_CHAR_RE``/``_FTS_TOKEN_RE``
两套重复分词，字符集只认 U+3400–U+9FFF/U+F900–U+FAFF 与
ASCII 字母数字。探针实测旧缺陷（基线 653fbab8）：

* 日文假名/韩文/西里尔文整段丢弃（segment=''、query=[]）；
* café→caf、naïve→na+ve、über→ber，重音字母劈词；
* CJK 扩展 B（U+20000 𠀀）丢弃；
* 组合字 e+U+0301 劈成 e + clair。

regex 2026.11.9 已在锁（requirements:799）、oss-registry 原
used:no、Apache-2.0 AND CNRI-Python。本批收
src/common/search_tokens.py 单出口为检索分词 Unicode 脚本/属性
唯一权威（regex 脚本判定 + 外壳产品契约：无空格脚本 bigram、
其余词原样小写、NFC 归一、查询去重上限、缺失不回落手写），
两处手写面删旧全委托；中文 bigram/英文原词/node.js/c++/
snake_case/3.14 与会话单字回退扫描契约不变。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.ai.conversation_store import _fts_index_text, _fts_query, _query_terms
from src.ai.knowledge.text import excerpt, fts_query, query_terms, segment_text
from src.common.search_tokens import (
    SearchTokenError,
    query_terms as common_query_terms,
    segment_text as common_segment_text,
    token_runs,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_regex_is_sole_search_token_authority() -> None:
    common = (REPO_ROOT / "src/common/search_tokens.py").read_text(encoding="utf-8")
    assert "import regex" in common
    for rel in ("src/ai/knowledge/text.py", "src/ai/conversation_store.py"):
        body = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "\\u3400" not in body, rel
        assert "src.common.search_tokens" in body or "..common.search_tokens" in body, rel


# --- 旧契约等价 -------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("中文 budget 预算", "中文 budget 预算"),
        ("预算客户", "预算 算客 客户"),
        ("钱", "钱"),
        ("node.js c++ snake_case 3.14", "node.js c++ snake_case 3.14"),
        ("Hello WORLD", "hello world"),
        ("", ""),
        ("!!! ???", ""),
    ],
)
def test_segment_text_legacy_equivalence(text: str, expected: str) -> None:
    assert segment_text(text) == expected
    assert common_segment_text(text) == expected


def test_query_terms_legacy_equivalence_and_cap() -> None:
    assert query_terms("中文 budget 预算") == ["中文", "budget", "预算"]
    assert query_terms("budget budget BUDGET") == ["budget"]
    assert len(query_terms(" ".join(f"w{i}" for i in range(100)))) == 32
    assert fts_query("中文 budget") == '"中文" OR "budget"'
    assert fts_query("!!!") is None


def test_conversation_legacy_contract() -> None:
    assert _fts_index_text("中文 budget 预算") == "中文 budget 预算"
    assert _fts_query("预算客户") == '"预算 算客 客户"'
    assert _fts_query("budget 预算") == '"budget" AND "预算"'
    # 单字中文 bigram 索引无对应 token：回退逐行扫描契约不变。
    assert _fts_query("钱") is None
    assert _fts_query("!!!") is None
    assert _query_terms("中文 budget") == ["中文", "budget"]


# --- 旧缺陷治愈 -------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected_segment,expected_terms",
    [
        ("ひらがな", "ひら らが がな", ["ひら", "らが", "がな"]),
        ("カタカナ", "カタ タカ カナ", ["カタ", "タカ", "カナ"]),
        ("한국어 검색", "한국 국어 검색", ["한국", "국어", "검색"]),
        ("café naïve über", "café naïve über", ["café", "naïve", "über"]),
        ("привет мир", "привет мир", ["привет", "мир"]),
        ("𠀀𠀁 test", "𠀀𠀁 test", ["𠀀𠀁", "test"]),
        ("éclair", "éclair", ["éclair"]),
        ("ㄅㄆㄇ", "ㄅㄆ ㄆㄇ", ["ㄅㄆ", "ㄆㄇ"]),
    ],
)
def test_unicode_scripts_no_longer_dropped_or_split(
    text: str, expected_segment: str, expected_terms: list
) -> None:
    assert segment_text(text) == expected_segment
    assert query_terms(text) == expected_terms
    assert _fts_index_text(text) == expected_segment


def test_conversation_unicode_query_and_single_char_fallback() -> None:
    assert _fts_query("한국어") == '"한국 국어"'
    assert _fts_query("café") == '"café"'
    assert _query_terms("café 한국어") == ["café", "한국어"]
    # 单字假名/谚文同单字中文：bigram 索引无 token，回退扫描。
    assert _fts_query("あ") is None
    assert _fts_query("한") is None


def test_mixed_script_order_preserved() -> None:
    assert segment_text("abc中文def") == "abc 中文 def"
    assert [(r.text, r.bigram) for r in token_runs("abc中文def")] == [
        ("abc", False),
        ("中文", True),
        ("def", False),
    ]
    # 跨脚本不拼 bigram：假名与谚文各自成 run。
    assert [r.text for r in token_runs("カナ한국")] == ["カナ", "한국"]


def test_excerpt_finds_unicode_token() -> None:
    body = "前文 " * 60 + "café 目标 " + "后文 " * 60
    assert "café" in excerpt(body, "café")


# --- fail-closed ------------------------------------------------------------


@pytest.mark.parametrize("bad", [123, b"bytes", ["x"], object()])
def test_non_string_shape_fails_closed(bad) -> None:
    with pytest.raises(SearchTokenError):
        token_runs(bad)
    with pytest.raises(SearchTokenError):
        common_segment_text(bad)


@pytest.mark.parametrize("bad_cap", [0, -1, True, 1.5, "32"])
def test_bad_max_terms_fails_closed(bad_cap) -> None:
    with pytest.raises(SearchTokenError):
        common_query_terms("budget", max_terms=bad_cap)


def test_none_is_empty_contract() -> None:
    assert token_runs(None) == []
    assert common_segment_text(None) == ""
    assert common_query_terms(None) == []
