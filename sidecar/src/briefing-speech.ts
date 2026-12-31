// Briefing speech core: the briefing read-aloud judgement
// (markdown link label kept, URL removal, line-start
// list-marker removal, markdown mark removal, whitespace
// collapse/strip, sentence punctuation split, max_chars
// hard-cut/packing, float/other max TypeError order) as
// a deterministic unit plan. This core stores nothing
// and reads nothing -- Python keeps the briefing text
// itself, TTS synthesis and broadcast state as single
// truth and passes typed facts only: per-codepoint class
// and the max kind/value. The text never crosses IPC;
// kept indices map back locally (-1 = inserted space).
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/tasks/briefing_speech.py): the rules are JARVIS's
// own judgement, moved here verbatim so briefing speech
// cleaning/chunking has ONE authority; the Python copy
// is deleted. Regex order preserved (link, URL, list
// marker, markdown marks, whitespace), list-marker
// backtracking preserved (leading \s* may cross lines,
// digit run backtracks before [.、)]), sentence split
// after 。！？；…, hard-cut then pack. One deliberate
// guard: max_chars < 1 looped forever in Python; the
// core returns max_nonpositive and Python raises
// ValueError fail-closed instead of hanging. Sidecar
// unavailable fails closed in Python: no fabricated
// speech text.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// speech judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BriefingSpeechCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BriefingSpeechCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BriefingSpeechCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function numArray(value: unknown): number[] {
  return Array.isArray(value)
    ? value.map((v) => (typeof v === "number" ? v : 0))
    : [];
}

// Per-codepoint classes from the Python fact extractor.
const CLS_SPACE = 1;
const CLS_NEWLINE = 2;
const CLS_LBRACKET = 3;
const CLS_RBRACKET = 4;
const CLS_LPAREN = 5;
const CLS_RPAREN = 6;
const CLS_MD_MARK = new Set([7, 8, 9, 10, 11, 12]); // # > * ` _ ~
const CLS_DASH = 13;
const CLS_BULLET = 14;
const CLS_MIDDOT = 15;
const CLS_DIGIT = 16;
const CLS_DOT = 17;
const CLS_IDEOGRAPHIC_COMMA = 18;
const CLS_H = 19;
const CLS_T = 20;
const CLS_P = 21;
const CLS_S = 22;
const CLS_COLON = 23;
const CLS_SLASH = 24;
const CLS_SENTENCE = 25;

interface Tok {
  i: number;
  c: number;
}

function isSpace(c: number): boolean {
  return c === CLS_SPACE || c === CLS_NEWLINE;
}

// \[([^\]]*)\]\([^)]*\) -> capture
function linkSub(toks: Tok[]): Tok[] {
  const out: Tok[] = [];
  let pos = 0;
  while (pos < toks.length) {
    if (toks[pos].c === CLS_LBRACKET) {
      let close = -1;
      for (let j = pos + 1; j < toks.length; j++) {
        if (toks[j].c === CLS_RBRACKET) {
          close = j;
          break;
        }
      }
      if (
        close >= 0 &&
        toks[close + 1]?.c === CLS_LPAREN
      ) {
        let end = -1;
        for (let k = close + 2; k < toks.length; k++) {
          if (toks[k].c === CLS_RPAREN) {
            end = k;
            break;
          }
        }
        if (end >= 0) {
          for (let j = pos + 1; j < close; j++) out.push(toks[j]);
          pos = end + 1;
          continue;
        }
      }
    }
    out.push(toks[pos]);
    pos++;
  }
  return out;
}

// https?://\S+ -> ""
function urlSub(toks: Tok[]): Tok[] {
  const out: Tok[] = [];
  let pos = 0;
  while (pos < toks.length) {
    let end = -1;
    if (
      toks[pos].c === CLS_H &&
      toks[pos + 1]?.c === CLS_T &&
      toks[pos + 2]?.c === CLS_T &&
      toks[pos + 3]?.c === CLS_P
    ) {
      for (const withS of [true, false]) {
        let q = pos + 4;
        if (withS) {
          if (toks[q]?.c !== CLS_S) continue;
          q++;
        }
        if (
          toks[q]?.c === CLS_COLON &&
          toks[q + 1]?.c === CLS_SLASH &&
          toks[q + 2]?.c === CLS_SLASH &&
          q + 3 < toks.length &&
          !isSpace(toks[q + 3].c)
        ) {
          end = q + 3;
          while (end < toks.length && !isSpace(toks[end].c)) end++;
          break;
        }
      }
    }
    if (end >= 0) {
      pos = end;
    } else {
      out.push(toks[pos]);
      pos++;
    }
  }
  return out;
}

function trailingWsEnd(toks: Tok[], from: number): number {
  let end = from;
  while (end < toks.length && isSpace(toks[end].c)) end++;
  return end;
}

// ^\s*(?:[-•·]|\d+[.、)])\s* (MULTILINE) -> ""
function listMatchEnd(toks: Tok[], pos: number): number {
  let wsRun = 0;
  while (pos + wsRun < toks.length && isSpace(toks[pos + wsRun].c)) wsRun++;
  for (let ws = wsRun; ws >= 0; ws--) {
    const p = pos + ws;
    const c = toks[p]?.c;
    if (c === CLS_DASH || c === CLS_BULLET || c === CLS_MIDDOT) {
      return trailingWsEnd(toks, p + 1);
    }
    let digits = 0;
    while (p + digits < toks.length && toks[p + digits].c === CLS_DIGIT) {
      digits++;
    }
    for (let d = digits; d >= 1; d--) {
      const q = toks[p + d]?.c;
      if (q === CLS_DOT || q === CLS_IDEOGRAPHIC_COMMA || q === CLS_RPAREN) {
        return trailingWsEnd(toks, p + d + 1);
      }
    }
  }
  return -1;
}

function listSub(toks: Tok[]): Tok[] {
  const out: Tok[] = [];
  let pos = 0;
  while (pos < toks.length) {
    if (pos === 0 || toks[pos - 1].c === CLS_NEWLINE) {
      const end = listMatchEnd(toks, pos);
      if (end > pos) {
        pos = end;
        continue;
      }
    }
    out.push(toks[pos]);
    pos++;
  }
  return out;
}

function cleanToks(classes: number[]): Tok[] {
  let toks: Tok[] = classes.map((c, i) => ({ i, c }));
  toks = linkSub(toks);
  toks = urlSub(toks);
  toks = listSub(toks);
  toks = toks.filter((t) => !CLS_MD_MARK.has(t.c));
  // \s+ -> " ", then strip
  const out: Tok[] = [];
  let pending = false;
  for (const t of toks) {
    if (isSpace(t.c)) {
      if (out.length > 0) pending = true;
    } else {
      if (pending) out.push({ i: -1, c: CLS_SPACE });
      pending = false;
      out.push(t);
    }
  }
  return out;
}

function cleanVerdict(p: Obj): Record<string, unknown> {
  return { units: cleanToks(numArray(p.classes)).map((t) => t.i) };
}

function splitVerdict(p: Obj): Record<string, unknown> {
  const clean = cleanToks(numArray(p.classes));
  if (clean.length === 0) return { chunks: [] };
  const maxKind = typeof p.max_kind === "string" ? p.max_kind : "other";
  const maxText = typeof p.max_text === "string" ? p.max_text : "";

  // re.split(r"(?<=[。！？；…])", clean), each stripped
  const sentences: Tok[][] = [];
  let cur: Tok[] = [];
  for (const t of clean) {
    cur.push(t);
    if (t.c === CLS_SENTENCE) {
      sentences.push(cur);
      cur = [];
    }
  }
  if (cur.length > 0) sentences.push(cur);

  const chunks: Tok[][] = [];
  let buf: Tok[] = [];
  for (const rawSentence of sentences) {
    let sentence = rawSentence.slice();
    while (sentence.length > 0 && isSpace(sentence[0].c)) sentence.shift();
    while (
      sentence.length > 0 &&
      isSpace(sentence[sentence.length - 1].c)
    ) {
      sentence.pop();
    }
    if (sentence.length === 0) continue;

    if (maxKind === "other") return { chunks: [], error: "max_compare" };
    if (maxKind === "float") {
      const max =
        maxText === "inf"
          ? Infinity
          : maxText === "-inf"
            ? -Infinity
            : Number(maxText);
      if (sentence.length > max) return { chunks: [], error: "slice_type" };
      if (buf.length + sentence.length <= max) {
        buf = buf.concat(sentence);
      } else {
        if (buf.length > 0) chunks.push(buf);
        buf = sentence;
      }
      continue;
    }
    let max: bigint;
    try {
      max = BigInt(maxText);
    } catch {
      return { chunks: [], error: "max_compare" };
    }
    if (max < 1n) return { chunks: [], error: "max_nonpositive" };
    while (BigInt(sentence.length) > max) {
      if (buf.length > 0) {
        chunks.push(buf);
        buf = [];
      }
      chunks.push(sentence.slice(0, Number(max)));
      sentence = sentence.slice(Number(max));
    }
    if (BigInt(buf.length + sentence.length) <= max) {
      buf = buf.concat(sentence);
    } else {
      if (buf.length > 0) chunks.push(buf);
      buf = sentence;
    }
  }
  if (buf.length > 0) chunks.push(buf);
  return {
    chunks: chunks
      .filter((chunk) => chunk.some((t) => !isSpace(t.c)))
      .map((chunk) => chunk.map((t) => t.i)),
  };
}

export interface BriefingSpeechRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchBriefingSpeech(
  request: BriefingSpeechRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.briefing_speech_space_id);
  switch (request.method) {
    case "clean":
      return cleanVerdict(params);
    case "split":
      return splitVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown briefing speech method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BriefingSpeechRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBriefingSpeech(request),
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
