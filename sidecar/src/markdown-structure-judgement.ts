// Markdown structure judgement core: the
// deterministic verdicts behind skill-import
// heading/description extraction and memory-import
// categorized bullet extraction -- top-level
// heading/paragraph selection, empty-heading skip
// (and category reset on the categorized face),
// image-only paragraph rejection, inline de-marking
// assembly (text/code spans, soft/hard breaks,
// image alt inclusion, html skipped, nested
// recursion, whitespace collapse with cross-segment
// word merging), and bullet-item collection
// (nested unordered flattened, ordered and
// blockquote items excluded, first-paragraph body,
// empty items filtered). This core stores nothing
// and reads nothing -- Python keeps the original
// text and passes typed facts only (token type and
// level, inline child kind tree, opaque word-piece
// indices, whitespace/strip booleans); original
// text never crosses IPC, words are refilled
// locally by index. Skill/memory import is a cold
// path (user-triggered import callers).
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
// in src/common/markdown_structure.py
// first_heading / first_paragraph /
// categorized_bullet_items): the rules are
// JARVIS's own judgement, moved here verbatim so
// markdown structure has ONE authority; the Python
// copy is deleted. Quirks preserved: only level-0
// headings/paragraphs count on the selection faces,
// an empty top-level heading resets the category,
// image alt text joins the assembled text but never
// makes a paragraph "has text", html_inline is
// skipped without traversing children, text/code
// children are never traversed, a bullet item's
// body is its first paragraph only, and items keep
// document order of their open token. Narrowing
// registered: markdown-it-py CommonMark parsing and
// word-piece extraction stay Python data plane
// (percentile/numpy precedent); only selection /
// assembly / collection judgement moved. Sidecar
// unavailable fails closed in Python: no structure
// verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: markdown structure judgement is
// owner-global at this seam and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MarkdownStructureCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MarkdownStructureCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MarkdownStructureCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;
type Words = number[][];

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function intOr(value: unknown, fallback = -1): number {
  return typeof value === "number" && Number.isInteger(value)
    ? value
    : fallback;
}

// --- inline assembly ------------------------------------------------

interface Segment {
  pieces: number[];
  leadWs: boolean;
  trailWs: boolean;
  hasWs: boolean;
}

function segmentOf(child: Obj): Segment {
  const pieces = Array.isArray(child.pieces)
    ? child.pieces.filter(
        (p): p is number =>
          typeof p === "number" && Number.isInteger(p) && p >= 0,
      )
    : [];
  return {
    pieces,
    leadWs: child.lead_ws === true,
    trailWs: child.trail_ws === true,
    hasWs: child.has_ws === true,
  };
}

// Assembly atoms: a word piece index, or -1 for a
// whitespace boundary. A nested/image subtree is
// first assembled on its own (deleted Python
// returns its collapsed, stripped text as one part),
// then spliced in as word pieces joined by single
// whitespace boundaries with no lead/trail space.
type Atom = number;
const WS: Atom = -1;

function segmentAtoms(child: Obj): Atom[] {
  const segment = segmentOf(child);
  const atoms: Atom[] = [];
  if (segment.pieces.length === 0) {
    if (segment.hasWs) atoms.push(WS);
    return atoms;
  }
  if (segment.leadWs) atoms.push(WS);
  segment.pieces.forEach((piece, index) => {
    if (index > 0) atoms.push(WS);
    atoms.push(piece);
  });
  if (segment.trailWs) atoms.push(WS);
  return atoms;
}

function wordsAtoms(words: Words): Atom[] {
  const atoms: Atom[] = [];
  words.forEach((word, index) => {
    if (index > 0) atoms.push(WS);
    atoms.push(...word);
  });
  return atoms;
}

// Collect assembly atoms + has-text in deleted
// Python _inline_text order.
function collectInline(
  children: Obj[],
  inImage: boolean,
  atoms: Atom[],
): boolean {
  let hasText = false;
  for (const child of children) {
    const kind = typeof child.kind === "string" ? child.kind : "";
    if (kind === "text" || kind === "code_inline") {
      atoms.push(...segmentAtoms(child));
      if (child.strip_nonempty === true && !inImage) hasText = true;
    } else if (kind === "softbreak" || kind === "hardbreak") {
      atoms.push(WS);
    } else if (kind === "image") {
      const sub: Atom[] = [];
      collectInline(asList(child.children), true, sub);
      atoms.push(...wordsAtoms(assemble(sub)));
    } else if (kind === "html_inline") {
      continue;
    } else {
      const nested = asList(child.children);
      if (nested.length > 0) {
        const sub: Atom[] = [];
        if (collectInline(nested, inImage, sub)) hasText = true;
        atoms.push(...wordsAtoms(assemble(sub)));
      }
    }
  }
  return hasText;
}

// Whitespace collapse over atoms: equivalent to
// re.sub(r"\s+", " ", "".join(parts)).strip() with
// word-piece indices standing in for the text.
function assemble(atoms: Atom[]): Words {
  const words: Words = [];
  let current: number[] | null = null;
  const flush = () => {
    if (current !== null && current.length > 0) words.push(current);
    current = null;
  };
  for (const atom of atoms) {
    if (atom === WS) {
      flush();
    } else {
      if (current === null) current = [];
      current.push(atom);
    }
  }
  flush();
  return words;
}

function inlineWords(token: Obj): { words: Words; hasText: boolean } {
  const atoms: Atom[] = [];
  const hasText = collectInline(asList(token.children), false, atoms);
  return { words: assemble(atoms), hasText };
}

// --- ops --------------------------------------------------------------

function tokensOf(params: Obj): Obj[] {
  if (params.input_ok !== true) return [];
  return asList(params.tokens);
}

function nextInline(tokens: Obj[], index: number): Obj | null {
  if (index + 1 < tokens.length && tokens[index + 1].type === "inline") {
    return tokens[index + 1];
  }
  return null;
}

function firstHeadingOp(params: Obj): Obj {
  const tokens = tokensOf(params);
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    if (token.type === "heading_open" && intOr(token.level) === 0) {
      const inline = nextInline(tokens, index);
      if (inline !== null) {
        const { words } = inlineWords(inline);
        if (words.length > 0) return { outcome: "ok", words };
      }
    }
  }
  return { outcome: "ok", words: [] };
}

function firstParagraphOp(params: Obj): Obj {
  const tokens = tokensOf(params);
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    if (token.type === "paragraph_open" && intOr(token.level) === 0) {
      const inline = nextInline(tokens, index);
      if (inline !== null) {
        const { words, hasText } = inlineWords(inline);
        if (words.length > 0 && hasText) {
          return { outcome: "ok", words };
        }
      }
    }
  }
  return { outcome: "ok", words: [] };
}

interface Entry {
  category: Words;
  body: Words | null;
  collect: boolean;
}

function categorizedOp(params: Obj): Obj {
  const tokens = tokensOf(params);
  const items: Entry[] = [];
  let category: Words = [];
  const listStack: string[] = [];
  const itemStack: Entry[] = [];
  let blockquoteDepth = 0;
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    const type = typeof token.type === "string" ? token.type : "";
    if (type === "blockquote_open") {
      blockquoteDepth += 1;
    } else if (type === "blockquote_close") {
      blockquoteDepth = Math.max(0, blockquoteDepth - 1);
    } else if (
      type === "heading_open" && intOr(token.level) === 0 &&
      blockquoteDepth === 0
    ) {
      const inline = nextInline(tokens, index);
      if (inline !== null) category = inlineWords(inline).words;
    } else if (type === "bullet_list_open") {
      listStack.push("bullet");
    } else if (type === "ordered_list_open") {
      listStack.push("ordered");
    } else if (type === "bullet_list_close" || type === "ordered_list_close") {
      if (listStack.length > 0) listStack.pop();
    } else if (type === "list_item_open") {
      const collect = listStack.length > 0 &&
        listStack[listStack.length - 1] === "bullet" &&
        blockquoteDepth === 0;
      const entry: Entry = { category, body: null, collect };
      itemStack.push(entry);
      if (collect) items.push(entry);
    } else if (type === "list_item_close") {
      if (itemStack.length > 0) itemStack.pop();
    } else if (type === "paragraph_open" && itemStack.length > 0) {
      const entry = itemStack[itemStack.length - 1];
      if (entry.collect && entry.body === null) {
        const inline = nextInline(tokens, index);
        if (inline !== null) entry.body = inlineWords(inline).words;
      }
    }
  }
  return {
    outcome: "ok",
    items: items
      .filter((entry) => entry.body !== null && entry.body.length > 0)
      .map((entry) => ({ category: entry.category, body: entry.body })),
  };
}

// --- dispatch -------------------------------------------------------

export interface MarkdownStructureRequest {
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

export function dispatchMarkdownStructure(
  request: MarkdownStructureRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.markdown_structure_space_id);
  switch (request.method) {
    case "first_heading":
      return firstHeadingOp(params);
    case "first_paragraph":
      return firstParagraphOp(params);
    case "categorized_bullet_items":
      return categorizedOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown markdown structure method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MarkdownStructureRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMarkdownStructure(request),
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
