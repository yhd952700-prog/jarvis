// Search-token judgement core: the deterministic
// verdicts behind src/common/search_tokens.py --
// token-run boundaries (no-space-script runs for
// Han/Hiragana/Katakana/Hangul/Bopomofo vs word
// runs whose first character is a letter/number
// and whose tail may add marks and _+#.-, never
// swallowing an adjacent no-space-script
// character), run expansion (bigram runs of
// length > 1 expand to overlapping bigrams,
// everything else stays one token), and query
// terms (positive-integer limit gate, dedupe in
// first-seen order, stop at the limit), in old
// short-circuit order. The former Python judgement
// is deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes staged in the old order (shape gate, NFC
// normalization, per-character script/category
// classification by the regex library, lowercase,
// truthiness/equality), extracting typed facts
// only: class codes, truthiness/equality booleans,
// counts and probe error sources. The text itself,
// tokens, exception text/reprs and display strings
// never cross IPC and are refilled locally; NFC,
// lowercasing and classification stay Python probe
// work. A core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python probes stay Python; only their typed
// facts enter IPC. Quirks preserved: a bigram run
// is one script only (adjacent Han+Hiragana split
// into two runs), word tails keep _+#.- even at
// the end (node.js / c++ / 3.14), single-character
// bigram runs stay whole, query dedupe is
// first-seen and the limit stops the scan.
// Narrowing registered: token identity for dedupe
// is an exact stored-string equality probe (str
// subclass hash/eq overrides not honoured), and
// classification probes every character up front
// where the legacy regex scan classified lazily.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: search-token calls carry no Space claim
// (the legacy API has none) and travel under the
// global_legacy envelope. A payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SearchTokensCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SearchTokensCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SearchTokensCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "search_tokens error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>, name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `search_tokens ${name} is not boolean`);
  }
  return value;
}

function countFact(
  params: Record<string, unknown>, name: string,
): number {
  const value = params[name];
  if (typeof value !== "number"
      || !Number.isInteger(value) || value < 0) {
    return fail(
      "bad_facts", `search_tokens ${name} is not a count`);
  }
  return value;
}

// Class code packing (adapter probe fact):
// code = script * 8 + category * 2 + joiner, where
// script 0 = none, 1..5 = Han/Hiragana/Katakana/
// Hangul/Bopomofo; category 0 = other, 1 = L,
// 2 = M, 3 = N; joiner = one of _+#.-
function judgeRuns(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const kind = params.kind;
  if (kind === "none" || kind === "empty") {
    return { action: "runs", runs: [] };
  }
  if (kind === "not_str") return { action: "refuse_shape" };
  if (kind !== "ok") {
    return fail("bad_facts", "search_tokens kind is unknown");
  }
  const codes = params.codes;
  if (!Array.isArray(codes)
      || !codes.every((item) => typeof item === "number"
        && Number.isInteger(item) && item >= 0 && item < 48)) {
    return fail(
      "bad_facts", "search_tokens codes is not class codes");
  }
  const scriptOf = (code: number) => Math.floor(code / 8);
  const categoryOf = (code: number) => Math.floor((code % 8) / 2);
  const joinerOf = (code: number) => code % 2 === 1;
  const runs: [number, number, boolean][] = [];
  let i = 0;
  while (i < codes.length) {
    const script = scriptOf(codes[i] as number);
    if (script > 0) {
      // Legacy alternation tries each no-space
      // script separately: one script per run.
      let j = i + 1;
      while (j < codes.length
          && scriptOf(codes[j] as number) === script) j++;
      runs.push([i, j, true]);
      i = j;
      continue;
    }
    const category = categoryOf(codes[i] as number);
    if (category === 1 || category === 3) {
      let j = i + 1;
      while (j < codes.length) {
        const code = codes[j] as number;
        if (scriptOf(code) !== 0) break;
        const tail = categoryOf(code);
        if (tail === 0 && !joinerOf(code)) break;
        j++;
      }
      runs.push([i, j, false]);
      i = j;
      continue;
    }
    i++;
  }
  return { action: "runs", runs };
}

function judgeExpand(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (!boolFact(params, "bigram_truthy")) {
    return { action: "single" };
  }
  const length = countFact(params, "lowered_length");
  if (length === 1) return { action: "single" };
  // Legacy range(len(lowered) - 1): a zero-length
  // bigram run expands to no tokens at all.
  return { action: "bigrams", count: Math.max(length - 1, 0) };
}

function judgeMaxTerms(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (params.kind !== "int" || boolFact(params, "lt_one")) {
    return { action: "refuse_shape" };
  }
  return { action: "continue" };
}

function judgeDedupe(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (!boolFact(params, "truthy") || boolFact(params, "eq_any")) {
    return { action: "skip" };
  }
  const kept = countFact(params, "kept_count");
  const limitText = params.max_terms;
  if (typeof limitText !== "string" || !/^\d+$/.test(limitText)) {
    return fail(
      "bad_facts", "search_tokens max_terms is not a count");
  }
  // Legacy appends, then breaks at len >= max_terms.
  return BigInt(kept + 1) >= BigInt(limitText)
    ? { action: "keep_break" }
    : { action: "keep" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  switch (method) {
    case "token_runs":
      if (params.phase === "runs") return judgeRuns(params);
      break;
    case "expand_run":
      if (params.phase === "expand") return judgeExpand(params);
      break;
    case "query_terms":
      if (params.phase === "max_terms") {
        return judgeMaxTerms(params);
      }
      if (params.phase === "dedupe") return judgeDedupe(params);
      break;
    default:
      return fail(
        "unknown_method",
        `unknown search_tokens method: ${method}`);
  }
  return fail(
    "unknown_phase",
    `unknown search_tokens phase: ${String(params.phase)}`);
}

export interface SearchTokensRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchSearchTokens(
  request: SearchTokensRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.search_tokens_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SearchTokensRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSearchTokens(request),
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
