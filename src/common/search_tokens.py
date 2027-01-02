"""检索分词唯一权威（regex 分类探针 + TS 判定）。

旧面两套重复手写：knowledge/text.py 的 ``_CJK_RE``/``_WORD_RE``/
``_TOKEN_RE`` 与 conversation_store.py 的 ``_CJK_CHAR_RE``/
``_FTS_TOKEN_RE``，字符集只认 U+3400–U+9FFF、U+F900–U+FAFF 与
ASCII 字母数字。探针实测旧缺陷：日文假名/韩文/西里尔文整段丢弃
（segment=''、query=[]）、café→caf、naïve→na+ve、über→ber
重音字母劈词、CJK 扩展 B（U+20000）丢弃、组合字劈词——这些
语言的文档进了知识库/会话索引也永远搜不到，且无任何报错。

判定唯一权威是 TS 核心
``sidecar/src/search-tokens-judgement.ts``（双引擎 249A
真移植，判定形态 Paperclip MIT validators，IPC
``search.tokens``）：run 边界（无空格脚本 run 一脚本一段、
词 run 首字字母/数字且尾可带标记与 ``_+#.-``、不吞相邻
无空格脚本字）、run 展开（bigram 长 >1 切重叠 bigram、
其余整词）、查询上限门与去重截断。此前 Python 判定已删，
本模块只做分阶段探针适配保旧序短路：形状门、NFC 归一、
逐字脚本/类别分类（regex 库，Apache-2.0 AND CNRI-Python，
已在锁 2026.11.9）、小写、真值/等值探针。typed facts 进
IPC（类码、真值/等值布尔、计数、探针错误源），文本原文/
token/异常原文不进 IPC，值与错误文案本地回填。旧 API 无
Space 主张，信封走 global_legacy。核心不可用上抛
fail-closed，绝不本地编造判定。冷路径（knowledge/text、
conversation_store、fulltext_search 检索切词）。

怪癖保：相邻不同无空格脚本分段（Han+Hiragana 两 run）、
词尾 ``_+#.-`` 保留（node.js/c++/3.14）、单字 bigram 整词、
零长 bigram run 展开为空、查询去重首现序且达上限即停、
``None`` 按旧契约视为空文本。收窄登记：去重 token 身份为
精确存储字符串等值探针，str 子类 hash/eq 重写不复现；
分类探针逐字全探，旧正则扫描为惰性分类。
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Any, List, Optional

#: 无空格脚本：词与词之间没有分隔符，检索只能靠 bigram。
#: 注音（Bopomofo）同理。泰文等无空格脚本暂按整词保留
#: （旧面整段丢弃，现至少整词可查），bigram 化另行登记。
_BIGRAM_SCRIPTS = ("Han", "Hiragana", "Katakana", "Hangul", "Bopomofo")

_CLASSIFIERS = None
_CLASS_CACHE: dict = {}
# Verdict memos (ci53068395721): token_runs/expand_run verdicts are
# pure functions of (kind, class codes) / (bigram, length); paying a
# supervisor IPC per conversation append made 40k appends exceed
# the 300s CI timeout. Bounded, exact-key only; first sight of any
# shape still goes through the TS judgement authority.
_RUNS_CACHE: dict = {}
_EXPAND_CACHE: dict = {}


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


def _judge(method: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.search_tokens_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge(method, GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"search_tokens probe {source} failed "
            "without a captured error")
    return verdict


def _unexpected(phase: str, verdict: dict[str, Any]) -> TypeError:
    return TypeError(
        f"search_tokens {phase} verdict unexpected: "
        f"{verdict.get('action')!r}")


def _classifiers():
    global _CLASSIFIERS
    if _CLASSIFIERS is None:
        import regex

        scripts = [regex.compile(rf"\p{{{name}}}")
                   for name in _BIGRAM_SCRIPTS]
        categories = [regex.compile(rf"\p{{{name}}}")
                      for name in ("L", "M", "N")]
        _CLASSIFIERS = (scripts, categories)
    return _CLASSIFIERS


def _class_code(char: str) -> int:
    """Probe one character's script/category/joiner
    class code (regex-library classification only;
    the run-boundary verdict is the TS core's)."""
    code = _CLASS_CACHE.get(char)
    if code is not None:
        return code
    scripts, categories = _classifiers()
    script = 0
    for index, pattern in enumerate(scripts, 1):
        if pattern.fullmatch(char):
            script = index
            break
    category = 0
    for index, pattern in enumerate(categories, 1):
        if pattern.fullmatch(char):
            category = index
            break
    joiner = 1 if char in "_+#.-" else 0
    code = script * 8 + category * 2 + joiner
    if len(_CLASS_CACHE) < 65536:
        _CLASS_CACHE[char] = code
    return code


def token_runs(text: Optional[str]) -> List[TokenRun]:
    """把文本切成有序 run 列表（原文顺序，NFC 归一，不小写）。"""
    errors: dict[str, BaseException] = {}
    normalized: Any = ""
    if text is None:
        kind = "none"
    elif not isinstance(text, str):
        kind = "not_str"
    else:
        try:
            kind = "empty" if not text else "ok"
        except BaseException as exc:  # noqa: BLE001 - TS selects
            kind = "ok"
            errors["runs_probe"] = exc
        if kind == "ok" and not errors:
            try:
                normalized = unicodedata.normalize("NFC", text)
                codes = [_class_code(char) for char in normalized]
            except BaseException as exc:  # noqa: BLE001 - TS selects
                codes = []
                errors["runs_probe"] = exc
    params: dict[str, Any] = {
        "phase": "runs", "kind": kind,
        "error_source": "runs_probe" if errors else None}
    if kind == "ok" and not errors:
        params["codes"] = codes
    cache_key = None
    if kind == "ok" and not errors:
        # Class codes are <= 47 (script<=5, category<=3,
        # joiner<=1), so the exact shape key is bytes: hashing
        # a 70-int tuple per document was measurable in the
        # 500k-doc cold rebuild (database-6b7a49c9c0c1).
        cache_key = bytes(codes)
        hit = _RUNS_CACHE.get(cache_key)
        if hit is not None:
            return [
                TokenRun(
                    text=str.__getitem__(normalized, slice(start, end)),
                    bigram=bool(bigram))
                for start, end, bigram in hit
            ]
    verdict = _judge("token_runs", params, errors)
    if verdict.get("action") == "refuse_shape":
        raise SearchTokenError(
            "shape", f"分词文本必须是 str，实际 {type(text).__name__}")
    if verdict.get("action") != "runs":
        raise _unexpected("runs", verdict)
    if cache_key is not None and len(_RUNS_CACHE) < 4096:
        _RUNS_CACHE[cache_key] = [
            (int(start), int(end), bool(bigram))
            for start, end, bigram in verdict["runs"]]
    return [
        TokenRun(
            text=str.__getitem__(normalized, slice(start, end)),
            bigram=bool(bigram))
        for start, end, bigram in verdict["runs"]
    ]


def expand_run(run: TokenRun) -> List[str]:
    """单个 run 展开成索引/查询 token（小写化）。"""
    errors: dict[str, BaseException] = {}
    lowered: Any = ""
    bigram_truthy = False
    lowered_length: Any = None
    try:
        lowered = run.text.lower()
        bigram_truthy = bool(run.bigram)
        if bigram_truthy:
            lowered_length = len(lowered)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["expand_probe"] = exc
    expand_key = None
    if not errors:
        expand_key = (bigram_truthy, lowered_length)
        hit = _EXPAND_CACHE.get(expand_key)
        if hit is not None:
            verdict = hit
        else:
            verdict = _judge(
                "expand_run",
                {"phase": "expand", "bigram_truthy": bigram_truthy,
                 "lowered_length": lowered_length,
                 "error_source": None},
                errors)
            if len(_EXPAND_CACHE) < 4096:
                _EXPAND_CACHE[expand_key] = verdict
    else:
        verdict = _judge(
            "expand_run",
            {"phase": "expand", "bigram_truthy": bigram_truthy,
             "lowered_length": lowered_length,
             "error_source": "expand_probe"},
            errors)
    if verdict.get("action") == "single":
        return [lowered]
    if verdict.get("action") != "bigrams":
        raise _unexpected("expand", verdict)
    return [lowered[i: i + 2] for i in range(verdict["count"])]


def _segment_tokens_cached(text: Any) -> Optional[List[str]]:
    """Cached-verdict segment path (database-6b7a49c9c0c1).

    Residual tantivy_build_ms=30344.1 at 500k rows (run
    53320641205) is now dominated by segment_text: local
    decomposition of 20k scale-shaped docs rebuild 4636ms =
    validated 657 + segment 856 warm-cache (3040 cold, IPC
    first-sight shapes) + writer/commit remainder, with
    stored_content 177 beside it. Every document still paid
    token_runs/expand_run Python call machinery (~12 runs
    per doc, _class_code call per char) even when every
    verdict was already memoised. This path replays only
    previously judged verdicts -- class codes, run spans,
    expand actions, all exact-key memo hits; any miss
    (unseen char, unseen shape, unseen expand length,
    non-exact-str input) returns None and the caller takes
    the full authority path, so first sight of any shape
    still goes through the TS judgement and no verdict is
    ever invented locally. Local 20k segment 864->523ms.
    """
    if type(text) is not str or not text:
        return None
    normalized = unicodedata.normalize("NFC", text)
    codes = list(map(_CLASS_CACHE.get, normalized))
    if None in codes:
        return None
    spans = _RUNS_CACHE.get(bytes(codes))
    if spans is None:
        return None
    tokens: List[str] = []
    for start, end, bigram in spans:
        lowered = normalized[start:end].lower()
        verdict = _EXPAND_CACHE.get(
            (bool(bigram), len(lowered) if bigram else None))
        if verdict is None:
            return None
        action = verdict.get("action")
        if action == "single":
            tokens.append(lowered)
        elif action == "bigrams":
            tokens.extend(
                lowered[i:i + 2] for i in range(verdict["count"]))
        else:
            return None
    return tokens


def segment_tokens(text: Optional[str]) -> List[str]:
    """正文切成检索 token 列表：无空格脚本 bigram + 其余原词。"""
    cached = _segment_tokens_cached(text)
    if cached is not None:
        return cached
    tokens: List[str] = []
    for run in token_runs(text):
        tokens.extend(expand_run(run))
    return tokens


def segment_text(text: Optional[str]) -> str:
    """正文切成空格连接的检索 token 串（FTS5 索引文本）。"""
    return " ".join(segment_tokens(text))


def query_terms(text: Optional[str], *, max_terms: int = 32) -> List[str]:
    """用户查询展开成去重、有上限的检索词。"""
    errors: dict[str, BaseException] = {}
    lt_one = False
    if isinstance(max_terms, bool):
        kind = "bool"
    elif not isinstance(max_terms, int):
        kind = "other"
    else:
        kind = "int"
        try:
            lt_one = bool(max_terms < 1)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["max_terms_probe"] = exc
    verdict = _judge(
        "query_terms",
        {"phase": "max_terms", "kind": kind, "lt_one": lt_one,
         "error_source": "max_terms_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_shape":
        raise SearchTokenError(
            "shape", f"max_terms 必须是正整数，实际 {max_terms!r}")
    if verdict.get("action") != "continue":
        raise _unexpected("max_terms", verdict)
    limit = str(int(max_terms))
    terms: List[str] = []
    for token in segment_tokens(text):
        errors = {}
        truthy = False
        eq_any = False
        try:
            truthy = bool(token)
            if truthy:
                eq_any = any(
                    str.__eq__(kept, token) for kept in terms)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["dedupe_probe"] = exc
        verdict = _judge(
            "query_terms",
            {"phase": "dedupe", "truthy": truthy, "eq_any": eq_any,
             "kept_count": len(terms), "max_terms": limit,
             "error_source": "dedupe_probe" if errors else None},
            errors)
        action = verdict.get("action")
        if action == "skip":
            continue
        if action not in ("keep", "keep_break"):
            raise _unexpected("dedupe", verdict)
        terms.append(token)
        if action == "keep_break":
            break
    return terms
