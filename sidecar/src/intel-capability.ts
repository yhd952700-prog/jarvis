// Intel capability-gap judgement core: parse the capability map
// (the ONLY comparison source, docs/capability-map.md -- layer
// headings and table rows, strict four states, evidence paths only
// from the table), judge which rows are relevant to a tracked
// candidate (topic matching over candidate name/description/topics
// against row layer/title/evidence-path tokens, generic stopwords
// never match), and build the full gap records (every row recorded,
// relevance only marks report display/proposal strategy, evidence
// capped, note text exact). Deterministic judgement only: this
// core reads no files and stores nothing -- Python keeps capability
// map file reading, GitHub fetching, gap persistence and report
// assembly as single truth and applies the verdict. Candidate
// name/description/topics/repo and the capability map text are
// public repository metadata / in-repo documentation and are the
// judgement input; no user content and no credential crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/intel/capabilities.py):
// - The four-state map parsing, stopword list, token matching,
//   relevance marking and exact Chinese note texts are JARVIS's
//   own judgement, moved here verbatim so capability-gap judgement
//   has ONE authority; the Python copy is deleted.
// - Python value semantics are kept for JSON-crossing values:
//   name/description ``or ""`` truthiness, Python strip/splitlines
//   whitespace, code-point evidence cap, and duplicate
//   row_id relevance sharing through the relevant-id set.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Intel scanning
//   is global, so calls travel under the global_legacy bucket,
//   which grants nothing. Sidecar unavailable fails closed in
//   Python: the scan raises -- no gap record is fabricated and no
//   relevance verdict is guessed locally.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";
export const CAPABILITY_MAP_RELATIVE = "docs/capability-map.md";

export class IntelCapabilityError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "IntelCapabilityError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new IntelCapabilityError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function reqString(value: unknown, field: string): string {
  if (typeof value !== "string") {
    fail("capability_invalid", `${field} must be a string`);
  }
  return value as string;
}

function optString(value: unknown, field: string): string {
  // Python ``value or ""`` for the typed adapter surface: null and
  // empty string both become "".
  if (value === null || value === undefined || value === "") return "";
  return reqString(value, field);
}

function reqStringList(value: unknown, field: string): string[] {
  if (!Array.isArray(value)) {
    fail("capability_invalid", `${field} must be a list`);
  }
  return value.map((item, index) => reqString(item, `${field}[${index}]`));
}

// Python str.strip() whitespace set (str.isspace): ASCII whitespace,
// \x1c-\x1f, \x85, and the Unicode space separators.
const PY_SPACE =
  "\\t\\n\\v\\f\\r \\x1c\\x1d\\x1e\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a" +
  "\\u2028\\u2029\\u202f\\u205f\\u3000";
const PY_STRIP_RE = new RegExp(`^[${PY_SPACE}]+|[${PY_SPACE}]+$`, "g");

function pyStrip(value: string): string {
  return value.replace(PY_STRIP_RE, "");
}

function pyStripChars(value: string, chars: string): string {
  let start = 0;
  let end = value.length;
  while (start < end && chars.includes(value[start])) start += 1;
  while (end > start && chars.includes(value[end - 1])) end -= 1;
  return value.slice(start, end);
}

// Python str.splitlines() boundaries.
const PY_SPLITLINES_RE = /\r\n|[\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029]/;

const STATE_MAP: ReadonlyArray<readonly [string, string, string]> = [
  ["🟢", "existing", "真接线"],
  ["🟡", "partial", "半成品"],
  ["🔴", "fake", "假实现"],
  ["⚫", "missing", "完全没有"],
];

const ROW_ID_RE = /^[0-9]+(?:\.[0-9]+)?$/;
const LAYER_RE = new RegExp(
  `^##[${PY_SPACE}]+([0-9]+)\\.[${PY_SPACE}]*(.+?)[${PY_SPACE}]*$`,
);
const PATH_RE =
  /(?<![A-Za-z0-9])((?:src|apps|scripts|docs|plugins|installer|packaging)\/[A-Za-z0-9_./-]+)/g;
const ENGLISH_TOKEN_RE = /[a-z0-9][a-z0-9._-]{2,}/g;
const CHINESE_TOKEN_RE = /[\u4e00-\u9fff]{2,}/g;
const MAX_EVIDENCE_CHARS = 600;

// Generic words never take part in topic matching, otherwise
// http/python/for would hit almost every row.
const STOPWORDS: ReadonlySet<string> = new Set([
  "a", "an", "and", "api", "apis", "app", "apps", "are", "async",
  "asyncio", "based", "built", "but", "can", "client", "code", "data",
  "easy", "fast", "file", "files", "for", "framework", "frameworks",
  "from", "generation", "has", "have", "http", "https", "into",
  "javascript", "library", "libraries", "model", "models", "new",
  "next", "not", "of", "on", "open", "over", "platform", "platforms",
  "project", "projects", "python", "server", "simple", "source",
  "support", "supports", "system", "systems", "test", "tests", "than",
  "that", "the", "then", "this", "to", "tool", "tools", "typescript",
  "under", "use", "used", "using", "via", "was", "web", "were",
  "will", "with", "you", "your",
]);

export interface CapabilityRow {
  row_id: string;
  layer: string;
  title: string;
  state: string;
  state_label: string;
  evidence: string;
  file_paths: string[];
}

function splitCells(line: string): string[] {
  return pyStripChars(pyStrip(line), "|")
    .split("|")
    .map((cell) => pyStrip(cell));
}

function extractPaths(text: string): string[] {
  const paths: string[] = [];
  for (const match of text.matchAll(PATH_RE)) {
    const value = pyStripChars(match[1], ".,;:)");
    // pyStripChars strips both ends; Python rstrip only the tail.
    // A path match always starts with a letter, so the head is
    // never one of the stripped chars and the result is identical.
    if (value && !paths.includes(value)) paths.push(value);
  }
  return paths;
}

export function parseCapabilityMap(text: string): CapabilityRow[] {
  const rows: CapabilityRow[] = [];
  let currentLayer = "未分层";
  for (const rawLine of text.split(PY_SPLITLINES_RE)) {
    const line = pyStrip(rawLine);
    const layerMatch = LAYER_RE.exec(line);
    if (layerMatch) {
      currentLayer = `${layerMatch[1]} ${layerMatch[2]}`;
      continue;
    }
    if (!line.startsWith("|") || !line.endsWith("|")) continue;
    const cells = splitCells(line);
    if (cells.length < 3 || !ROW_ID_RE.test(cells[0])) continue;
    let state: string | null = null;
    let stateLabel = "";
    for (const [icon, status, label] of STATE_MAP) {
      if (cells[2].includes(icon)) {
        state = status;
        stateLabel = label;
        break;
      }
    }
    if (state === null) continue;
    const evidence = cells.slice(3).filter((cell) => cell).join(" | ");
    rows.push({
      row_id: cells[0],
      layer: currentLayer,
      title: cells[1],
      state,
      state_label: stateLabel,
      evidence,
      file_paths: extractPaths(evidence),
    });
  }
  return rows;
}

function candidateTokens(candidate: Obj): Set<string> {
  const haystack = [
    optString(candidate.name, "candidate.name"),
    optString(candidate.description, "candidate.description"),
    ...reqStringList(candidate.topics ?? [], "candidate.topics"),
  ]
    .join(" ")
    .toLowerCase();
  const tokens = new Set<string>();
  for (const match of haystack.matchAll(ENGLISH_TOKEN_RE)) {
    const token = pyStripChars(match[0], "._-");
    if (!STOPWORDS.has(token)) tokens.add(token);
  }
  for (const match of haystack.matchAll(CHINESE_TOKEN_RE)) {
    if (!STOPWORDS.has(match[0])) tokens.add(match[0]);
  }
  tokens.delete("");
  return tokens;
}

function rowTokens(row: CapabilityRow): Set<string> {
  // Only title, layer and evidence paths; never the whole prose
  // (URLs / generic words are not a matching basis).
  const haystack = `${row.layer} ${row.title}`.toLowerCase();
  const tokens = new Set<string>();
  for (const match of haystack.matchAll(ENGLISH_TOKEN_RE)) {
    tokens.add(match[0]);
  }
  for (const match of haystack.matchAll(CHINESE_TOKEN_RE)) {
    tokens.add(match[0]);
  }
  // File paths split on / _ . - so agent_runtime.py is not one word.
  for (const part of row.file_paths.join(" ").toLowerCase().split(/[^a-z0-9]+/)) {
    if (part.length >= 3) tokens.add(part);
  }
  return tokens;
}

function rowFromPayload(value: unknown, index: number): CapabilityRow {
  const row = asObj(value);
  return {
    row_id: reqString(row.row_id, `rows[${index}].row_id`),
    layer: reqString(row.layer, `rows[${index}].layer`),
    title: reqString(row.title, `rows[${index}].title`),
    state: reqString(row.state, `rows[${index}].state`),
    state_label: reqString(row.state_label, `rows[${index}].state_label`),
    evidence: reqString(row.evidence, `rows[${index}].evidence`),
    file_paths: reqStringList(row.file_paths, `rows[${index}].file_paths`),
  };
}

function rowsFromPayload(params: Obj): CapabilityRow[] {
  if (!Array.isArray(params.rows)) {
    fail("capability_invalid", "rows must be a list");
  }
  return (params.rows as unknown[]).map((row, index) =>
    rowFromPayload(row, index),
  );
}

export function selectRelevantIndices(
  candidate: Obj,
  rows: CapabilityRow[],
): number[] {
  const tokens = candidateTokens(candidate);
  if (tokens.size === 0) return [];
  const indices: number[] = [];
  rows.forEach((row, index) => {
    for (const token of rowTokens(row)) {
      if (tokens.has(token)) {
        indices.push(index);
        break;
      }
    }
  });
  return indices;
}

export function judgeParse(params: Obj): Record<string, unknown> {
  const text = reqString(params.text, "text");
  return { rows: parseCapabilityMap(text) };
}

export function judgeSelect(params: Obj): Record<string, unknown> {
  const candidate = asObj(params.candidate);
  const rows = rowsFromPayload(params);
  return { indices: selectRelevantIndices(candidate, rows) };
}

export function judgeGaps(params: Obj): Record<string, unknown> {
  const candidate = asObj(params.candidate);
  const rows = rowsFromPayload(params);
  const assessedAt = reqString(params.assessed_at, "assessed_at");
  const mapPath =
    params.map_path === undefined
      ? CAPABILITY_MAP_RELATIVE
      : reqString(params.map_path, "map_path");
  const repoUrl = candidate.repo_url ?? null;
  const relevantIds = new Set(
    selectRelevantIndices(candidate, rows).map((index) => rows[index].row_id),
  );
  const topicNote = relevantIds.size
    ? "主题匹配：是"
    : "主题匹配：否（能力地图无对应项）";
  const records = rows.map((row) => {
    // Python evidence[:600] counts code points, not UTF-16 units.
    const evidence =
      [...row.evidence].slice(0, MAX_EVIDENCE_CHARS).join("") || "-";
    return {
      repo_url: repoUrl,
      capability: `${row.row_id} ${row.title}`,
      status: row.state,
      file_paths: [...row.file_paths],
      assessed_at: assessedAt,
      note:
        `唯一对照源：${mapPath}；层：${row.layer}；` +
        `状态：${row.state_label}；${topicNote}；证据：${evidence}`,
      relevant: relevantIds.has(row.row_id),
    };
  });
  return { records };
}

export interface IntelCapabilityRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchIntelCapability(
  request: IntelCapabilityRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.capability_space_id);
  switch (request.method) {
    case "parse":
      return judgeParse(params);
    case "select":
      return judgeSelect(params);
    case "gaps":
      return judgeGaps(params);
    default:
      return fail(
        "unknown_method",
        `unknown intel capability method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelCapabilityRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchIntelCapability(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
