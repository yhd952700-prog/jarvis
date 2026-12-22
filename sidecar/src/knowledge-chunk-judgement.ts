// Knowledge chunk judgement core: the deterministic
// verdicts behind knowledge-ingest text chunking --
// fixed-window offsets with overlap normalisation,
// sentence-boundary grouping with overlap fallback,
// heading hierarchy stack, paragraph / table / code
// block division, grouping size cap, overlong hard
// cut, short parent-body merge into the following
// child section, and cross-page sentence stitching
// with the twice-size cap, in the deleted Python
// evaluation order. This core stores nothing and
// reads nothing -- Python keeps the document text
// and heading titles and passes typed facts only
// (lengths, line-prefix probes, heading character-
// class strings, equality tokens, suffix character
// classes); original text never crosses IPC, and
// chunk bodies and titles are refilled locally.
// Document ingest / embedding chunking is a cold
// path (documents, knowledge text, embedding).
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/knowledge/chunker.py chunk_text /
// chunk_by_sentences / chunk_document_structured /
// chunk_paged_document and helpers): the rules are
// JARVIS's own judgement, moved here verbatim so
// knowledge chunking has ONE authority; the Python
// copy is deleted. Quirks preserved: overlap at or
// over size halves by floor division, empty text
// returns before the size gate, tables and code
// blocks never split or merge, hard-cut pieces that
// strip to empty drop out, a short parent body
// merges only into a deeper child section within
// the size cap, paged stitching absorbs only the
// next page opening and stops at twice the size,
// and conversion errors captured by the Python
// adapter replay in the old evaluation order. One
// registered deviation: chunk_text with a
// non-positive size never terminates in the deleted
// Python (step <= 0); this core refuses instead of
// looping forever. Sidecar unavailable fails closed
// in Python: no chunk verdict is fabricated and
// nothing is ingested.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: knowledge chunk judgement is owner-global
// at this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class KnowledgeChunkCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "KnowledgeChunkCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new KnowledgeChunkCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function intList(value: unknown): number[] {
  return Array.isArray(value)
    ? value.filter(
      (v): v is number => typeof v === "number" && Number.isInteger(v),
    )
    : [];
}

// --- Python numeric parameter model -------------------------------
// chunk_size / chunk_overlap facts: int (decimal string, arbitrary
// precision), bool, float, or other (adapter probe errors replay).

type PyNum =
  | { kind: "int"; big: bigint }
  | { kind: "float"; value: number }
  | { kind: "other"; probes: Obj };

function pyNum(fact: unknown): PyNum {
  const obj = asObj(fact);
  if (obj.t === "int" && typeof obj.v === "string") {
    try {
      return { kind: "int", big: BigInt(obj.v) };
    } catch {
      return { kind: "int", big: 0n };
    }
  }
  if (obj.t === "bool") return { kind: "int", big: obj.v ? 1n : 0n };
  if (obj.t === "float") {
    if (obj.v === "inf") return { kind: "float", value: Infinity };
    if (obj.v === "-inf") return { kind: "float", value: -Infinity };
    if (obj.v === "nan") return { kind: "float", value: NaN };
    return { kind: "float", value: num(obj.v) };
  }
  return { kind: "other", probes: asObj(obj.probes) };
}

class ReplaySignal extends Error {
  op: string;
  ref: number;
  constructor(op: string, ref: number) {
    super(op);
    this.op = op;
    this.ref = ref;
  }
}

function replayOther(value: PyNum, op: string): never {
  if (value.kind === "other") {
    const probe = asObj(value.probes[op]);
    if (typeof probe.error === "number") {
      throw new ReplaySignal(op, probe.error);
    }
  }
  throw new ReplaySignal(op, -1);
}

// Python comparison: returns -1/0/1, or null when NaN is involved
// (every ordering comparison is False in Python then).
function cmpPy(a: PyNum, b: PyNum, op: string): number | null {
  if (a.kind === "other") replayOther(a, op);
  if (b.kind === "other") replayOther(b, op);
  if (a.kind === "int" && b.kind === "int") {
    return a.big < b.big ? -1 : a.big > b.big ? 1 : 0;
  }
  const af = a.kind === "float" ? a.value : null;
  const bf = b.kind === "float" ? b.value : null;
  if ((af !== null && Number.isNaN(af)) || (bf !== null && Number.isNaN(bf))) {
    return null;
  }
  if (a.kind === "int" && bf !== null) {
    if (bf === Infinity) return -1;
    if (bf === -Infinity) return 1;
    if (Number.isInteger(bf) && Math.abs(bf) < 9e15) {
      const bb = BigInt(bf);
      return a.big < bb ? -1 : a.big > bb ? 1 : 0;
    }
    const av = Number(a.big);
    return av < bf ? -1 : av > bf ? 1 : 0;
  }
  if (b.kind === "int" && af !== null) {
    const inner = cmpPy(b, a, op);
    return inner === null ? null : -inner;
  }
  const x = af as number;
  const y = bf as number;
  return x < y ? -1 : x > y ? 1 : 0;
}

function pyInt(value: number): PyNum {
  return { kind: "int", big: BigInt(Math.trunc(value)) };
}

// Adapter probe results for comparisons Python itself evaluated
// (non-numeric params); the core still decides which comparison
// the deleted judgement reached and what follows from it.
let probeResults: Obj = {};

function probeBool(op: string): boolean | null {
  const value = probeResults[op];
  return typeof value === "boolean" ? value : null;
}

function gePy(a: PyNum, b: PyNum, op: string): boolean {
  if (a.kind === "other" || b.kind === "other") {
    const probed = probeBool(op);
    if (probed !== null) return probed;
  }
  const c = cmpPy(a, b, op);
  return c !== null && c >= 0;
}

function gtPy(a: PyNum, b: PyNum, op: string): boolean {
  if (a.kind === "other" || b.kind === "other") {
    const probed = probeBool(op);
    if (probed !== null) return probed;
  }
  const c = cmpPy(a, b, op);
  return c !== null && c > 0;
}

function lePy(a: PyNum, b: PyNum, op: string): boolean {
  if (a.kind === "other" || b.kind === "other") {
    const probed = probeBool(op);
    if (probed !== null) return probed;
  }
  const c = cmpPy(a, b, op);
  return c !== null && c <= 0;
}

function ltPy(a: PyNum, b: PyNum, op: string): boolean {
  if (a.kind === "other" || b.kind === "other") {
    const probed = probeBool(op);
    if (probed !== null) return probed;
  }
  const c = cmpPy(a, b, op);
  return c !== null && c < 0;
}

// size // 2 with Python floor-division semantics.
function floorHalf(value: PyNum, op: string): PyNum {
  if (value.kind === "other") replayOther(value, op);
  if (value.kind === "int") {
    const half = value.big / 2n;
    return {
      kind: "int",
      big: value.big % 2n !== 0n && value.big < 0n ? half - 1n : half,
    };
  }
  return { kind: "float", value: Math.floor(value.value / 2) };
}

// a - b for numeric params (step / overlap arithmetic).
function subPy(a: PyNum, b: PyNum, op: string): PyNum {
  if (a.kind === "other") replayOther(a, op);
  if (b.kind === "other") replayOther(b, op);
  if (a.kind === "int" && b.kind === "int") {
    return { kind: "int", big: a.big - b.big };
  }
  const av = a.kind === "float" ? a.value : Number(a.big);
  const bv = b.kind === "float" ? b.value : Number(b.big);
  return { kind: "float", value: av - bv };
}

function isIntPy(value: PyNum): boolean {
  return value.kind === "int";
}

// Overlap normalisation shared by chunk_text (halve only) and the
// structured path (halve, then clamp negative to zero).
function normaliseOverlap(
  size: PyNum,
  overlap: PyNum,
  clampNegative: boolean,
): PyNum {
  let out = overlap;
  if (gePy(out, size, "ge")) out = floorHalf(size, "floordiv2");
  if (clampNegative && ltPy(out, pyInt(0), "lt0")) out = pyInt(0);
  return out;
}

function offsetOut(value: bigint): number | string {
  return value <= 9007199254740991n && value >= -9007199254740991n
    ? Number(value)
    : value.toString();
}

// --- chunk_text ----------------------------------------------------

function textOp(params: Obj): Obj {
  if (!params.truthy) return { offsets: [] };
  const length = num(params.length);
  const size = pyNum(params.size);
  const overlap = normaliseOverlap(size, pyNum(params.overlap), false);
  if (size.kind === "other") replayOther(size, "add_size");
  if (length < 0) return { length_error: true, offsets: [] };
  if (!isIntPy(size)) replayOther(overlap, "slice_size");
  const sizeBig = (size as { big: bigint }).big;
  const step = subPy(size, overlap, "sub_step");
  if (!isIntPy(step)) {
    // First slice is integral; a float second start inside the
    // text makes the second slice raise.
    const stepValue = (step as { value: number }).value;
    if (stepValue < length) replayOther(overlap, "slice_size");
    return { offsets: [[0, offsetOut(sizeBig)]] };
  }
  const stepBig = (step as { big: bigint }).big;
  if (stepBig <= 0n) {
    fail(
      "nonterminating_step",
      "chunk_text step is not positive; refusing instead of "
        + "looping forever",
    );
  }
  const offsets: Array<Array<number | string>> = [];
  let start = 0n;
  const lenBig = BigInt(length);
  while (start < lenBig) {
    offsets.push([offsetOut(start), offsetOut(start + sizeBig)]);
    start += stepBig;
  }
  return { offsets };
}

// --- chunk_by_sentences ---------------------------------------------

function sentencesOp(params: Obj): Obj {
  if (!params.truthy || !params.stripped_nonempty) {
    return { spans: [], chunks: [] };
  }
  const cls = typeof params.cls === "string" ? params.cls : "";
  const size = pyNum(params.size);
  const overlap = pyNum(params.overlap);
  // Sentence spans from the character-class string: split after
  // sentence punctuation plus whitespace, exactly the deleted
  // regex (?<=[.!?])\s+ over class representatives.
  const spans: Array<[number, number]> = [];
  const separator = /(?<=[.!?]) +/g;
  let spanStart = 0;
  let match: RegExpExecArray | null;
  while ((match = separator.exec(cls)) !== null) {
    spans.push([spanStart, match.index]);
    spanStart = match.index + match[0].length;
  }
  spans.push([spanStart, cls.length]);
  const sentences = spans.filter(([s, e]) => /[^ ]/.test(cls.slice(s, e)));
  const chunks: Obj[] = [];
  let current: number[] = [];
  let currentLength = 0;
  sentences.forEach(([s, e], index) => {
    const sentenceLen = e - s + 1;
    if (gtPy(pyInt(currentLength + sentenceLen), size, "gt_size")
      && current.length > 0) {
      const joinedLen = current.reduce(
        (acc, i) => acc + (sentences[i][1] - sentences[i][0]), 0,
      ) + current.length - 1;
      // overlap_start = max(0, joined_len - overlap); a float or
      // non-numeric overlap makes the slice raise in Python.
      const rest = subPy(pyInt(joinedLen), overlap, "len_sub_overlap");
      if (!isIntPy(rest)) replayOther(overlap, "slice_overlap");
      const restBig = (rest as { big: bigint }).big;
      chunks.push({
        kind: "overlap",
        sentences: [...current],
        start: offsetOut(restBig > 0n ? restBig : 0n),
      });
      current = [index];
      currentLength = sentenceLen;
    } else {
      current.push(index);
      currentLength += sentenceLen;
    }
  });
  if (current.length > 0) {
    chunks.push({ kind: "joined", sentences: [...current] });
  }
  return { spans: sentences, chunks };
}

// --- structured: block division -------------------------------------

const MD_HEADING_RE = /^(#{1,6}) +(.+?) *$/;
const CHAPTER_RE =
  /^(第[0-9０-９一二三四五六七八九十百千零两]+)([章节篇部])(?: *[:：、]? *[^\n]{0,60})?$/;
const CN_ITEM_RE = /^[一二三四五六七八九十]+、 *[^\n]{0,60}$/;
const HEADING_MAX_LEN = 80;

function detectHeading(
  line: Obj,
): { level: number; titleSpan: [number, number] } | null {
  const strippedLen = num(line.stripped_len);
  if (strippedLen === 0 || strippedLen > HEADING_MAX_LEN) return null;
  const cls = typeof line.cls === "string" ? line.cls : "";
  const md = MD_HEADING_RE.exec(cls);
  if (md) {
    const titleStart = cls.length - md[2].length
      - (cls.length - cls.trimEnd().length);
    return {
      level: md[1].length,
      titleSpan: [titleStart, titleStart + md[2].length],
    };
  }
  const chapter = CHAPTER_RE.exec(cls);
  if (chapter) {
    return {
      level: chapter[2] === "节" ? 2 : 1,
      titleSpan: [0, strippedLen],
    };
  }
  if (CN_ITEM_RE.test(cls)) {
    return { level: 3, titleSpan: [0, strippedLen] };
  }
  return null;
}

function structuredBlocksOp(params: Obj): Obj {
  if (!params.truthy || !params.stripped_nonempty) {
    return { empty: true, blocks: [] };
  }
  const size = pyNum(params.size);
  if (lePy(size, pyInt(0), "le0")) {
    fail("chunk_size_positive", "chunk_size must be positive");
  }
  normaliseOverlap(size, pyNum(params.overlap), true);
  const lines = asList(params.lines);
  const blocks: Obj[] = [];
  let paragraph: number[] = [];
  const flushParagraph = () => {
    if (paragraph.length > 0) {
      blocks.push({
        kind: "text",
        start: paragraph[0],
        end: paragraph[paragraph.length - 1] + 1,
      });
      paragraph = [];
    }
  };
  let index = 0;
  while (index < lines.length) {
    const line = lines[index];
    const fence = num(line.fence);
    if (fence !== 0) {
      flushParagraph();
      const start = index;
      index += 1;
      while (index < lines.length) {
        const closing = num(lines[index].fence) === fence;
        index += 1;
        if (closing) break;
      }
      blocks.push({ kind: "code", start, end: index });
      continue;
    }
    if (line.table === true) {
      flushParagraph();
      const start = index;
      while (index < lines.length && lines[index].table === true) {
        index += 1;
      }
      blocks.push({ kind: "table", start, end: index });
      continue;
    }
    const heading = detectHeading(line);
    if (heading !== null) {
      flushParagraph();
      blocks.push({
        kind: "heading",
        start: index,
        end: index + 1,
        level: heading.level,
        title_span: heading.titleSpan,
      });
      index += 1;
      continue;
    }
    if (num(line.stripped_len) === 0) {
      flushParagraph();
      index += 1;
      continue;
    }
    paragraph.push(index);
    index += 1;
  }
  flushParagraph();
  return { empty: false, blocks };
}

// --- structured: grouping --------------------------------------------

function structuredGroupOp(params: Obj): Obj {
  const size = pyNum(params.size);
  const overlap = normaliseOverlap(size, pyNum(params.overlap), true);
  const blocks = asList(params.blocks);
  const chunks: Obj[] = [];
  const stack: Array<{ level: number; block: number }> = [];
  let path: number[] = [];
  let buffer: number[] = [];
  let bufferLen = 0;
  const flushBuffer = () => {
    if (buffer.length > 0) {
      chunks.push({ kind: "buffer", blocks: [...buffer], path: [...path] });
      buffer = [];
      bufferLen = 0;
    }
  };
  blocks.forEach((block, blockIndex) => {
    const kind = String(block.kind ?? "");
    if (kind === "heading") {
      flushBuffer();
      const level = num(block.level);
      while (stack.length > 0 && stack[stack.length - 1].level >= level) {
        stack.pop();
      }
      stack.push({ level, block: blockIndex });
      path = stack.map((item) => item.block);
      return;
    }
    const bodyLen = num(block.eff_len);
    if (bodyLen === 0) return;
    if (kind === "code" || kind === "table") {
      flushBuffer();
      chunks.push({ kind: "single", block: blockIndex, path: [...path] });
      return;
    }
    if (gtPy(pyInt(bodyLen), size, "gt_size")) {
      flushBuffer();
      // Hard cut through chunk_text: overlap halves again there
      // when it reaches size; a float size makes the slice raise.
      const cutOverlap = normaliseOverlap(size, overlap, false);
      if (!isIntPy(size)) replayOther(overlap, "slice_size");
      const sizeBig = (size as { big: bigint }).big;
      const step = subPy(size, cutOverlap, "sub_step");
      if (!isIntPy(step)) {
        if ((step as { value: number }).value < bodyLen) {
          replayOther(overlap, "slice_size");
        }
        chunks.push({
          kind: "piece", block: blockIndex, start: 0,
          end: offsetOut(sizeBig), path: [...path],
        });
        return;
      }
      const stepBig = (step as { big: bigint }).big;
      if (stepBig <= 0n) {
        fail(
          "nonterminating_step",
          "chunk_text step is not positive; refusing instead of "
            + "looping forever",
        );
      }
      let start = 0n;
      const lenBig = BigInt(bodyLen);
      while (start < lenBig) {
        chunks.push({
          kind: "piece", block: blockIndex,
          start: offsetOut(start), end: offsetOut(start + sizeBig),
          path: [...path],
        });
        start += stepBig;
      }
      return;
    }
    let projected = bufferLen + (buffer.length > 0 ? 2 : 0) + bodyLen;
    if (buffer.length > 0 && gtPy(pyInt(projected), size, "gt_size")) {
      flushBuffer();
      projected = bodyLen;
    }
    buffer.push(blockIndex);
    bufferLen = projected;
  });
  flushBuffer();
  return { chunks };
}

// --- structured: short parent merge -----------------------------------

const MIN_STANDALONE_BODY = 40;

function nonProse(chunk: Obj): boolean {
  const prefix = asObj(chunk.non_prose_prefix);
  return prefix.pipe === true || prefix.backtick === true
    || prefix.tilde === true;
}

function structuredMergeOp(params: Obj): Obj {
  const size = pyNum(params.size);
  const chunks = asList(params.chunks)
    .map((chunk, index) => ({ chunk, index }))
    .filter(({ chunk }) => chunk.strip_nonempty === true);
  const groups: Array<{ members: number[]; pathFrom: number }> = [];
  for (const { chunk, index } of chunks) {
    const prev = groups[groups.length - 1];
    if (prev) {
      const prevChunk = asObj(asList(params.chunks)[prev.pathFrom]);
      const prevFirst = asObj(asList(params.chunks)[prev.members[0]]);
      const prevLen = prev.members.reduce(
        (acc, member) => acc + num(asList(params.chunks)[member].len)
          + (acc > 0 ? 2 : 0),
        0,
      );
      const prevPath = intList(prevChunk.path_tokens);
      const path = intList(chunk.path_tokens);
      if (
        prevLen < MIN_STANDALONE_BODY
        && !nonProse(prevFirst)
        && !nonProse(chunk)
        && path.length > prevPath.length
        && prevPath.every((token, i) => path[i] === token)
        && lePy(pyInt(prevLen + 2 + num(chunk.len)), size, "le_size")
      ) {
        prev.members.push(index);
        prev.pathFrom = index;
        continue;
      }
    }
    groups.push({ members: [index], pathFrom: index });
  }
  return {
    groups: groups.map((group) => ({
      members: group.members,
      path_from: group.pathFrom,
    })),
  };
}

// --- paged stitching ---------------------------------------------------

function endsWithSentence(suffixCls: string): boolean {
  let text = suffixCls.replace(/ +$/, "");
  while (text.length > 0 && text.endsWith(")")) {
    text = text.slice(0, -1).replace(/ +$/, "");
  }
  return text.length > 0 && text.endsWith(".");
}

function isMergeable(chunk: Obj): boolean {
  if (num(chunk.stripped_len) === 0) return false;
  if (chunk.starts_fence === true || chunk.ends_fence === true) return false;
  const lines = asList(chunk.lines).filter((line) => line.blank !== true);
  return !lines.every((line) => line.table === true);
}

function pagedOp(params: Obj): Obj {
  const size = pyNum(params.size);
  const chunks = asList(params.chunks);
  // max_merged = max(chunk_size * 2, chunk_size), computed even
  // when there are no chunks; non-numeric sizes replay the
  // adapter probe for that expression.
  let maxMerged: PyNum;
  if (size.kind === "other") {
    if (chunks.length === 0 && params.max2_error === true) {
      replayOther(size, "max2");
    }
    maxMerged = size;
  } else if (size.kind === "int") {
    maxMerged = { kind: "int", big: size.big * 2n > size.big
      ? size.big * 2n : size.big };
  } else {
    maxMerged = { kind: "float", value: Math.max(size.value * 2, size.value) };
  }
  const groups: Obj[] = [];
  let cursor = 0;
  while (cursor < chunks.length) {
    const startChunk = chunks[cursor];
    const startPage = num(startChunk.page);
    let textLen = num(startChunk.len);
    let rstripLen = num(startChunk.rstrip_len);
    let suffix = String(startChunk.suffix_cls ?? "");
    const pageNumbers: number[] = [startPage];
    let lastPage = startPage;
    const members: number[] = [cursor];
    const mergeableTail = isMergeable(startChunk);
    while (
      mergeableTail
      && !endsWithSentence(suffix)
      && cursor + 1 < chunks.length
      && num(chunks[cursor + 1].page) !== lastPage
    ) {
      const next = chunks[cursor + 1];
      if (!isMergeable(next)) break;
      if (gtPy(pyInt(textLen + 2 + num(next.len)), maxMerged, "gt_max")) {
        break;
      }
      const nextSuffix = String(next.suffix_cls ?? "");
      suffix = next.suffix_whole === true
        ? suffix + "  " + nextSuffix
        : nextSuffix;
      textLen = rstripLen + 2 + num(next.lstrip_len);
      rstripLen = rstripLen + 2 + num(next.stripped_len);
      const nextPage = num(next.page);
      for (let page = lastPage + 1; page <= nextPage; page += 1) {
        if (!pageNumbers.includes(page)) pageNumbers.push(page);
      }
      lastPage = nextPage;
      cursor += 1;
      members.push(cursor);
      if (cursor + 1 < chunks.length
        && num(chunks[cursor + 1].page) === lastPage) {
        break;
      }
    }
    groups.push({ members, page: startPage, pages: pageNumbers });
    cursor += 1;
  }
  return { groups };
}

// --- dispatch -----------------------------------------------------------

export interface KnowledgeChunkRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchKnowledgeChunk(
  request: KnowledgeChunkRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  probeResults = asObj(params.probe_results);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.knowledge_chunk_space_id);
  try {
    switch (request.method) {
      case "text":
        return textOp(params);
      case "sentences":
        return sentencesOp(params);
      case "structured_blocks":
        return structuredBlocksOp(params);
      case "structured_group":
        return structuredGroupOp(params);
      case "structured_merge":
        return structuredMergeOp(params);
      case "paged":
        return pagedOp(params);
      default:
        return fail(
          "unknown_method",
          `unknown knowledge chunk method: ${String(request.method)}`,
        );
    }
  } catch (error) {
    if (error instanceof ReplaySignal) {
      return { outcome: "replay", op: error.op, ref: error.ref };
    }
    throw error;
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as KnowledgeChunkRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchKnowledgeChunk(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
