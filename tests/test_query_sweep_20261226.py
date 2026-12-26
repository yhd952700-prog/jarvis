"""query-sweep: search query judgement authority.

Defects: LIKE escaping hand-copied in three places; substring
search used .lower() without NFC/casefold (composed vs decomposed
accents, ß/ss never match); several search endpoints took an
uncapped q (file walk + content scan per query).
"""
import inspect
import pathlib
import sqlite3


def test_query_text_authority():
    from src.common.query_text import (
        contains_folded, find_folded, fold_query, like_contains_pattern,
        like_escape)
    # NFC + casefold: decomposed query matches composed text, ß == ss
    assert fold_query("  Cafe\u0301 ") == "café"
    assert contains_folded("Café menu", fold_query("cafe\u0301"))
    assert contains_folded("STRASSE", fold_query("straße"))
    assert contains_folded("İstanbul", fold_query("i\u0307stanbul"))
    assert not contains_folded("abc", fold_query("abd"))
    assert contains_folded("abc", "")
    # span maps back to original offsets despite ß -> ss expansion
    assert find_folded("a Straße b", fold_query("strasse")) == (2, 8)
    assert find_folded("abc", fold_query("x")) is None
    # LIKE literal escaping
    assert like_escape(r"50%_x\y") == r"50\%\_x\\y"
    assert like_contains_pattern("a%b") == r"%a\%b%"
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (v TEXT)")
    conn.executemany("INSERT INTO t VALUES (?)",
                     [("50% off",), ("500 off",), ("a_b",), ("acb",)])
    for needle, want in (("50%", ["50% off"]), ("a_b", ["a_b"])):
        rows = [r[0] for r in conn.execute(
            "SELECT v FROM t WHERE v LIKE ? ESCAPE '\\'",
            (like_contains_pattern(needle),))]
        assert rows == want


def test_search_endpoints_cap_query_length():
    from src.gateway import connections, files, knowledge_enterprise, skills
    cases = [
        (files.search_files, "q", 2000),
        (files.search_all_files, "q", 2000),
        (knowledge_enterprise.get_documents, "q", 2000),
        (knowledge_enterprise.get_memories, "q", 2000),
        (connections.search_notion_pages, "query", 2000),
        (skills.list_skills, "q", 500),
        (skills.list_skills, "category", 100),
        (skills.list_skills, "source_tier", 100),
    ]
    for fn, name, cap in cases:
        param = inspect.signature(fn).parameters[name]
        caps = [getattr(m, "max_length", None)
                for m in getattr(param.default, "metadata", [])]
        assert cap in caps, (fn.__name__, name, param.default)


def test_no_hand_copied_like_escape():
    root = pathlib.Path(__file__).resolve().parents[1]
    offenders = []
    for f in (root / "src").rglob("*.py"):
        if f.name == "query_text.py":
            continue
        src = f.read_text()
        if '.replace("%", "\\\\%")' in src or ".replace('%', '\\\\%')" in src:
            offenders.append(str(f.relative_to(root)))
    assert offenders == [], offenders


def test_file_snippet_folded_match(tmp_path):
    from src.common.query_text import fold_query
    from src.gateway.files import _content_snippet
    p = tmp_path / "a.txt"
    p.write_text("Die Straße ist lang, Café offen", encoding="utf-8")
    snippet = _content_snippet(str(p), fold_query("strasse"))
    assert snippet is not None and "Straße" in snippet
    snippet = _content_snippet(str(p), fold_query("cafe\u0301"))
    assert snippet is not None and "Café" in snippet
