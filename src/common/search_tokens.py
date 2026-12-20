"""检索分词唯一权威（regex，全球扩展第二十三批分片 A）。

旧面两套重复手写：knowledge/text.py 的 ``_CJK_RE``/``_WORD_RE``/
``_TOKEN_RE`` 与 conversation_store.py 的 ``_CJK_CHAR_RE``/
``_FTS_TOKEN_RE``，字符集只认 U+3400–U+9FFF、U+F900–U+FAFF 与
ASCII 字母数字。探针实测旧缺陷：日文假名/韩文/西里尔文整段丢弃
（segment=''、query=[]）、café→caf、naïve→na+ve、über→ber
重音字母劈词、CJK 扩展 B（U+20000）丢弃、组合字劈词——这些
语言的文档进了知识库/会话索引也永远搜不到，且无任何报错。

本模块是全仓唯一的「检索分词」出口：

1. Unicode 脚本/属性判定归 regex（Apache-2.0 AND CNRI-Python，
   已在锁 2026.11.9）——Han/假名/谚文/注音等无空格脚本与
   字母/标记/数字属性都由库判定，不再手写码点区间。regex
   缺失直接 ImportError，绝不回落手写面（回落即第二权威）。
2. 外壳只留产品契约：无空格脚本 run 切重叠 bigram（单字保留
   单字）、其余字母/数字词原样保留并小写、词内 ``_+#.-``
   保留（node.js/c++/snake_case/3.14 旧契约）、NFC 归一后
   分词（组合字与预组合字同 token）、查询词去重且有上限。
3. fail-closed：非字符串形状、非法查询上限一律抛
   ``SearchTokenError``；``None`` 按旧契约视为空文本。
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import List, Optional

#: 无空格脚本：词与词之间没有分隔符，检索只能靠 bigram。
#: 注音（Bopomofo）同理。泰文等无空格脚本暂按整词保留
#: （旧面整段丢弃，现至少整词可查），bigram 化另行登记。
_BIGRAM_SCRIPTS = ("Han", "Hiragana", "Katakana", "Hangul", "Bopomofo")

_PATTERN = None


class SearchTokenError(ValueError):
    """检索分词失败（fail-closed）。``reason`` 为机读分类。"""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


@dataclass(frozen=True)
class TokenRun:
    """一段连续同类文本：``bigram=True`` 为无空格脚本 run。"""

    text: str
    bigram: bool


def _pattern():
    global _PATTERN
    if _PATTERN is None:
        import regex

        bigram_alt = "|".join(rf"(\p{{{name}}}+)" for name in _BIGRAM_SCRIPTS)
        excluded = "".join(rf"\p{{{name}}}" for name in _BIGRAM_SCRIPTS)
        # 词首字母/数字、词内再加标记与 _+#.-（旧契约）；字符类
        # 差集（regex V1）保证词不吞相邻无空格脚本字符。
        word = (
            rf"([[\p{{L}}\p{{N}}]--[{excluded}]]"
            rf"[[[\p{{L}}\p{{M}}\p{{N}}]--[{excluded}]]_+#.\-]*)"
        )
        _PATTERN = regex.compile(bigram_alt + "|" + word, regex.V1)
    return _PATTERN


def token_runs(text: Optional[str]) -> List[TokenRun]:
    """把文本切成有序 run 列表（原文顺序，NFC 归一，不小写）。"""
    if text is None:
        return []
    if not isinstance(text, str):
        raise SearchTokenError(
            "shape", f"分词文本必须是 str，实际 {type(text).__name__}"
        )
    if not text:
        return []
    normalized = unicodedata.normalize("NFC", text)
    runs: List[TokenRun] = []
    for match in _pattern().finditer(normalized):
        # 前 len(_BIGRAM_SCRIPTS) 个捕获组是无空格脚本，最后一个是词。
        runs.append(
            TokenRun(
                text=match.group(0),
                bigram=match.lastindex <= len(_BIGRAM_SCRIPTS),
            )
        )
    return runs


def expand_run(run: TokenRun) -> List[str]:
    """单个 run 展开成索引/查询 token（小写化）。"""
    lowered = run.text.lower()
    if not run.bigram or len(lowered) == 1:
        return [lowered]
    return [lowered[i : i + 2] for i in range(len(lowered) - 1)]


def segment_tokens(text: Optional[str]) -> List[str]:
    """正文切成检索 token 列表：无空格脚本 bigram + 其余原词。"""
    tokens: List[str] = []
    for run in token_runs(text):
        tokens.extend(expand_run(run))
    return tokens


def segment_text(text: Optional[str]) -> str:
    """正文切成空格连接的检索 token 串（FTS5 索引文本）。"""
    return " ".join(segment_tokens(text))


def query_terms(text: Optional[str], *, max_terms: int = 32) -> List[str]:
    """用户查询展开成去重、有上限的检索词。"""
    if isinstance(max_terms, bool) or not isinstance(max_terms, int) or max_terms < 1:
        raise SearchTokenError(
            "shape", f"max_terms 必须是正整数，实际 {max_terms!r}"
        )
    terms: List[str] = []
    seen = set()
    for token in segment_tokens(text):
        if token and token not in seen:
            seen.add(token)
            terms.append(token)
            if len(terms) >= max_terms:
                break
    return terms
