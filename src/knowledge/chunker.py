"""Text chunker for the embedding pipeline.

Dual-engine sole authority (146 batch A): chunking judgement
(fixed-window offsets with overlap normalisation, sentence
grouping, heading hierarchy, block division, grouping cap,
hard cut, short parent-body merge, cross-page stitching)
lives ONLY in the TypeScript core
``sidecar/src/knowledge-chunk-judgement.ts`` (IPC
``knowledge.chunk``, global_legacy envelope). This module is
a thin adapter: it extracts typed facts (lengths, line-prefix
probes, heading character-class strings, equality tokens,
suffix character classes) and refills chunk bodies and
heading titles locally -- document text and titles never
cross IPC. Core unavailable fails closed: the call raises
and no chunk verdict is fabricated, nothing is ingested.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.common.chunking_value import (
    heading_path_or_raise,
    index_or_raise,
    page_or_raise,
    pages_or_raise,
    paged_input_or_raise,
    text_or_raise,
)
from src.dual_engine import knowledge_chunk as _contract


@dataclass(frozen=True)
class TextChunk:
    """A chunk plus the heading path it belongs to.

    ``text`` is the body only; ``context_header`` is the breadcrumb that makes a
    fragment such as "如下所示：" meaningful once it leaves its section.
    ``page`` is the 1-based source page for paged formats (PDF); ``None`` for
    formats without pages. It is stored in chunk metadata so a search hit can
    say "来自第 N 页".
    """

    text: str
    heading_path: tuple[str, ...] = ()
    index: int = 0
    page: int | None = None
    #: Page range covered by this chunk, e.g. ``(2, 3)`` for a chunk that
    #: starts on page 2 and continues onto page 3. Single-page chunks carry
    #: ``(page,)``; non-paged formats carry ``()``.
    pages: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        # 直构形状判定（chunking-check）：垃圾不 repr 骑行。
        object.__setattr__(self, "text", text_or_raise(self.text))
        object.__setattr__(
            self, "heading_path", heading_path_or_raise(self.heading_path))
        object.__setattr__(self, "index", index_or_raise(self.index))
        if self.page is not None:
            object.__setattr__(self, "page", page_or_raise(self.page))
        object.__setattr__(self, "pages", pages_or_raise(self.pages))

    @property
    def context_header(self) -> str:
        return " / ".join(self.heading_path)

    @property
    def embed_text(self) -> str:
        """Text handed to the embedder and shown to the model on a hit."""
        header = self.context_header
        return f"[{header}]\n{self.text}" if header else self.text


# --- typed-fact extraction -------------------------------------------

_SENTENCE_END = frozenset("。！？.!?…")
_CLOSING_MARKS = "\"'”’）)】]」』》"
_CN_SMALL = frozenset("一二三四五六七八九十")
_CN_BIG = frozenset("百千零两")


def _param_probes(
    size: Any, overlap: Any,
) -> tuple[dict[str, BaseException], dict[str, bool]]:
    """Capture Python-semantics errors for parameter operations.

    The TS core decides which operation the deleted Python
    judgement would have reached first and replays that error;
    probing only records what Python itself raises.
    """
    ops = {
        "ge": lambda: overlap >= size,
        "floordiv2": lambda: size // 2,
        "le0": lambda: size <= 0,
        "lt0": lambda: overlap < 0,
        "add_size": lambda: 0 + size,
        "slice_size": lambda: "x"[0:size],
        "sub_step": lambda: size - overlap,
        "gt_size": lambda: 0 > size,  # noqa: SIM300 - order pins error text
        "le_size": lambda: 0 <= size,  # noqa: SIM300 - order pins error text
        "len_sub_overlap": lambda: 0 - overlap,
        "slice_overlap": lambda: "x"[0:overlap],
        "max2": lambda: max(size * 2, size),
        "gt_max": lambda: 0 > max(size * 2, size),  # noqa: SIM300
    }
    errors: dict[str, BaseException] = {}
    results: dict[str, bool] = {}
    for name, probe in ops.items():
        try:
            value = probe()
        except Exception as exc:  # noqa: BLE001 - replayed verbatim
            errors[name] = exc
        else:
            if isinstance(value, bool):
                results[name] = value
    return errors, results


def _param_fact(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"t": "bool", "v": 1 if value else 0}
    if isinstance(value, int):
        return {"t": "int", "v": str(value)}
    if isinstance(value, float):
        if value != value:
            return {"t": "float", "v": "nan"}
        if value == float("inf"):
            return {"t": "float", "v": "inf"}
        if value == float("-inf"):
            return {"t": "float", "v": "-inf"}
        return {"t": "float", "v": value}
    return {"t": "other"}


def _judge(
    method: str,
    params: dict[str, Any],
    probes: tuple[dict[str, BaseException], dict[str, bool]],
) -> dict[str, Any]:
    errors, results = probes
    params = {**params, "probe_results": results,
              "probe_errors": sorted(errors)}
    try:
        result = _contract.judge(method, "", params)
    except _contract.KnowledgeChunkRefusalError as exc:
        if exc.reason == "chunk_size_positive":
            raise ValueError(str(exc)) from None
        raise
    if isinstance(result, dict) and result.get("outcome") == "replay":
        op = str(result.get("op") or "")
        captured = errors.get(op)
        if captured is not None:
            raise captured
        raise TypeError(
            "slice indices must be integers or None or have an "
            "__index__ method")
    return result


def _heading_cls(stripped: str) -> str:
    """Character-class string for heading detection.

    Structural characters keep themselves; digits and Chinese
    numerals collapse to class representatives; everything else
    is ``x``. The title text itself never crosses IPC.
    """
    out = []
    for char in stripped:
        if char in "#、:：章节篇部第":
            out.append(char)
        elif char.isspace():
            out.append(" ")
        elif "0" <= char <= "9":
            out.append("1")
        elif "０" <= char <= "９":
            out.append("１")
        elif char in _CN_SMALL:
            out.append("一")
        elif char in _CN_BIG:
            out.append("百")
        else:
            out.append("x")
    return "".join(out)


def _sentence_cls(stripped: str) -> str:
    return "".join(
        char if char in ".!?" else " " if char.isspace() else "x"
        for char in stripped
    )


def _suffix_cls(text: str) -> tuple[str, bool]:
    """Trailing whitespace/closer run plus the preceding char,
    as character classes, for the sentence-end judgement."""
    index = len(text)
    while index > 0 and (
        text[index - 1].isspace() or text[index - 1] in _CLOSING_MARKS
    ):
        index -= 1
    start = index - 1 if index > 0 else 0
    out = []
    for char in text[start:]:
        if char.isspace():
            out.append(" ")
        elif char in _CLOSING_MARKS:
            out.append(")")
        elif char in _SENTENCE_END:
            out.append(".")
        else:
            out.append("x")
    return "".join(out), start == 0


# --- public API --------------------------------------------------------


def chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
    separator: str = "\n",
) -> list[str]:
    """Split text into overlapping fixed-window chunks."""
    text = text_or_raise(text)
    probes = _param_probes(chunk_size, chunk_overlap)
    truthy = bool(text)
    length = -1
    length_error: BaseException | None = None
    if truthy:
        try:
            length = len(text)
        except Exception as exc:  # noqa: BLE001 - replayed in old order
            length_error = exc
    result = _judge("text", {
        "truthy": truthy,
        "length": length,
        "size": _param_fact(chunk_size),
        "overlap": _param_fact(chunk_overlap),
    }, probes)
    if result.get("length_error") and length_error is not None:
        raise length_error
    return [text[int(start):int(end)] for start, end in result["offsets"]]


def chunk_by_sentences(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
) -> list[str]:
    """Chunk text by sentences, preserving sentence boundaries."""
    text = text_or_raise(text)
    probes = _param_probes(chunk_size, chunk_overlap)
    truthy = bool(text)
    stripped = text.strip() if truthy else ""
    result = _judge("sentences", {
        "truthy": truthy,
        "stripped_nonempty": bool(stripped),
        "cls": _sentence_cls(stripped),
        "size": _param_fact(chunk_size),
        "overlap": _param_fact(chunk_overlap),
    }, probes)
    sentences = [stripped[start:end] for start, end in result["spans"]]
    chunks: list[str] = []
    for chunk in result["chunks"]:
        joined = " ".join(sentences[i] for i in chunk["sentences"])
        if chunk["kind"] == "overlap":
            chunks.append(joined[int(chunk["start"]):])
        else:
            chunks.append(joined)
    return chunks


def chunk_document_structured(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
) -> list[TextChunk]:
    """Chunk ``text`` by heading hierarchy, paragraphs, tables and code."""
    text = text_or_raise(text)
    probes = _param_probes(chunk_size, chunk_overlap)
    truthy = bool(text)
    stripped_nonempty = bool(text.strip()) if truthy else False
    lines = text.splitlines() if stripped_nonempty else []
    line_facts = []
    stripped_lines = []
    for raw in lines:
        stripped = raw.strip()
        stripped_lines.append(stripped)
        line_facts.append({
            "stripped_len": len(stripped),
            "fence": 1 if stripped.startswith("```")
            else 2 if stripped.startswith("~~~") else 0,
            "table": stripped.startswith("|"),
            "cls": _heading_cls(stripped) if len(stripped) <= 80 else "",
        })
    size_fact = _param_fact(chunk_size)
    overlap_fact = _param_fact(chunk_overlap)
    divided = _judge("structured_blocks", {
        "truthy": truthy,
        "stripped_nonempty": stripped_nonempty,
        "size": size_fact,
        "overlap": overlap_fact,
        "lines": line_facts,
    }, probes)
    if divided.get("empty"):
        return []
    blocks = divided["blocks"]
    bodies: list[str] = []
    titles: list[str] = []
    block_facts = []
    for block in blocks:
        kind = block["kind"]
        start, end = int(block["start"]), int(block["end"])
        if kind == "heading":
            span = block["title_span"]
            title = stripped_lines[start][int(span[0]):int(span[1])].strip()
            titles.append(title)
            bodies.append("")
            block_facts.append({
                "kind": kind, "eff_len": 0, "level": int(block["level"]),
            })
            continue
        titles.append("")
        if kind == "code":
            body = "\n".join(lines[start:end]).strip("\n")
        else:
            body = "\n".join(lines[start:end]).strip()
        effective = body.strip()
        bodies.append(effective)
        block_facts.append({
            "kind": kind, "eff_len": len(effective), "level": 0,
        })
    grouped = _judge("structured_group", {
        "size": size_fact,
        "overlap": overlap_fact,
        "blocks": block_facts,
    }, probes)
    prelim: list[tuple[str, tuple[str, ...]]] = []
    chunk_facts = []
    title_tokens: dict[str, int] = {}
    for chunk in grouped["chunks"]:
        path = tuple(titles[int(i)] for i in chunk["path"])
        if chunk["kind"] == "buffer":
            body = "\n\n".join(
                bodies[int(i)] for i in chunk["blocks"]).strip()
        elif chunk["kind"] == "single":
            body = bodies[int(chunk["block"])]
        else:
            body = bodies[int(chunk["block"])][
                int(chunk["start"]):int(chunk["end"])].strip()
        prelim.append((body, path))
        lstripped = body.lstrip()
        chunk_facts.append({
            "len": len(body),
            "strip_nonempty": bool(body.strip()),
            "non_prose_prefix": {
                "pipe": lstripped.startswith("|"),
                "backtick": lstripped.startswith("```"),
                "tilde": lstripped.startswith("~~~"),
            },
            "path_tokens": [
                title_tokens.setdefault(title, len(title_tokens))
                for title in path
            ],
        })
    merged = _judge("structured_merge", {
        "size": size_fact,
        "chunks": chunk_facts,
    }, probes)
    chunks: list[TextChunk] = []
    for group in merged["groups"]:
        body = "\n\n".join(prelim[int(i)][0] for i in group["members"])
        path = prelim[int(group["path_from"])][1]
        chunks.append(TextChunk(body, path, len(chunks)))
    return chunks


def chunk_paged_document(
    pages: list[tuple[int, str]],
    chunk_size: int = 512,
    chunk_overlap: int = 50,
) -> list[TextChunk]:
    """Chunk a paged document, stitching sentences across pages."""
    pages = paged_input_or_raise(pages)
    probes = _param_probes(chunk_size, chunk_overlap)
    flat: list[tuple[Any, TextChunk]] = []
    for page_number, page_text in pages:
        for chunk in chunk_document_structured(
            page_text, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        ):
            flat.append((page_number, chunk))
    chunk_facts = []
    for page_number, chunk in flat:
        suffix, suffix_whole = _suffix_cls(chunk.text)
        stripped = chunk.text.strip()
        chunk_facts.append({
            "page": page_number if isinstance(page_number, int)
            and not isinstance(page_number, bool) else 0,
            "len": len(chunk.text),
            "rstrip_len": len(chunk.text.rstrip()),
            "lstrip_len": len(chunk.text.lstrip()),
            "stripped_len": len(stripped),
            "suffix_cls": suffix,
            "suffix_whole": suffix_whole,
            "starts_fence": stripped.startswith("```"),
            "ends_fence": stripped.endswith("```"),
            "lines": [{
                "blank": not line.strip(),
                "table": line.strip().startswith("|"),
            } for line in stripped.splitlines()],
        })
    result = _judge("paged", {
        "size": _param_fact(chunk_size),
        "max2_error": "max2" in probes[0],
        "chunks": chunk_facts,
    }, probes)
    chunks: list[TextChunk] = []
    for group in result["groups"]:
        members = [int(i) for i in group["members"]]
        text = flat[members[0]][1].text
        for member in members[1:]:
            text = text.rstrip() + "\n\n" + flat[member][1].text.lstrip()
        start_page = flat[members[0]][0]
        page_numbers = tuple(int(p) for p in group["pages"])
        chunks.append(TextChunk(
            text.strip(),
            flat[members[0]][1].heading_path,
            len(chunks),
            page=start_page,
            pages=page_numbers,
        ))
    return chunks
