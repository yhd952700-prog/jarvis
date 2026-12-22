// Suggest-C judgement core: the deterministic
// verdicts behind the backend-suggestion-C
// surface (src/gateway/be_suggest_c.py) --
// export bundle verification (problem selection
// and order, verified-member count, manifest
// format gate, checksum missing/mismatch order,
// import-supported key sort), member checksum
// key ordering (Python codepoint sort), plugin
// devkit scaffold slug shaping and package
// validation problem selection/order, email
// attachment metadata selection (dict/filename
// gate, filename cap length, mime source
// precedence, size value), and calendar conflict
// overlap selection. This core stores nothing
// and reads nothing -- Python keeps member
// names, filenames, titles, manifest values and
// permission manifests, passing typed facts only
// (probe outcomes, counts, lengths, comparison
// results); originals never cross IPC and are
// refilled locally, and a probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Webhook
// delivery signing (secret-adjacent) and browser
// isolation keys (identity-adjacent) stay Python
// and are NOT judged here; zip reading, sha256,
// and permission-manifest normalisation (the
// existing skill-manifest TS core) stay Python
// probes/data plane. Cold paths (bundle import
// check, plugin devkit, inbox attachment meta,
// calendar conflict read); a core outage fails
// closed and no verdict is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/be_suggest_c.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// suggest-C judgement has ONE authority; the
// Python copy is deleted. Quirks preserved:
// problem order follows the old append order
// (unsafe members, manifest presence/parse,
// format, then checksum entries in manifest
// order); a manifest that parses to a non-dict
// raises at the format read when truthy and at
// the checksum read when falsy; checksum read
// errors surface in manifest order after earlier
// problems; import-supported keys sort by Python
// codepoint order; slug keeps alnum/dash/
// underscore per Python str.isalnum and falls
// back to "my-plugin" only when the whole slug
// is empty; attachment filename caps at
// 200 chars, mime falls back mime -> mimeType ->
// empty by truthiness; calendar overlap is the
// strict start < ev_end and ev_start < new_end
// with end-or-start fallbacks and None-start
// events skipped.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the suggest-C surface
// is owner-global at this seam); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SuggestCCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SuggestCCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SuggestCCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

// Python string sort: lexicographic by code point.
function pyCompare(a: string, b: string): number {
  const ai = Array.from(a);
  const bi = Array.from(b);
  const n = Math.min(ai.length, bi.length);
  for (let i = 0; i < n; i += 1) {
    const d = (ai[i].codePointAt(0) ?? 0) - (bi[i].codePointAt(0) ?? 0);
    if (d !== 0) return d;
  }
  return ai.length - bi.length;
}

function sortedKeys(value: unknown): string[] {
  return asArr(value).map((k) => String(k)).sort(pyCompare);
}

// --- bundle verify --------------------------------------------------

function bundleVerifyOp(params: Obj): Obj {
  if (params.bad_zip === true) {
    return {
      error_source: null, ok: false,
      problems: [{ code: "bad_zip" }],
      members: 0, verified_members: 0, import_supported: [],
    };
  }
  const problems: Obj[] = [];
  asArr(params.unsafe).forEach((unsafe, index) => {
    if (unsafe === true) problems.push({ code: "unsafe_member", index });
  });
  const state = String(params.manifest_state ?? "");
  if (state === "missing") problems.push({ code: "manifest_missing" });
  if (state === "parse_error") problems.push({ code: "manifest_parse" });
  // Non-dict manifest: truthy raises at the format read,
  // falsy at the checksum read (old evaluation order).
  if (params.manifest_error === "format_get") {
    return { error_source: "manifest_format_get", problems };
  }
  if (params.manifest_truthy === true && params.format_ok !== true) {
    problems.push({ code: "format" });
  }
  if (params.manifest_error === "checksums_get") {
    return { error_source: "manifest_checksums_get", problems };
  }
  if (params.checksums_error === true) {
    return { error_source: "checksums_items", problems };
  }
  let verified = 0;
  const entries = asArr(params.checksums);
  for (let index = 0; index < entries.length; index += 1) {
    const entry = asObj(entries[index]);
    if (entry.present !== true) {
      problems.push({ code: "checksum_missing", index });
      continue;
    }
    if (entry.read_error === true) {
      return { error_source: `checksum_read:${index}`, problems };
    }
    if (entry.match === true) {
      verified += 1;
    } else {
      problems.push({ code: "checksum_mismatch", index });
    }
  }
  if (params.import_supported_error === true) {
    return { error_source: "import_supported_keys", problems };
  }
  return {
    error_source: null,
    ok: problems.length === 0,
    problems,
    members: Number(params.member_count ?? 0),
    verified_members: verified,
    import_supported: sortedKeys(params.import_supported_keys),
  };
}

// --- member checksums -----------------------------------------------

function memberChecksumsOp(params: Obj): Obj {
  if (params.sort_error === true) {
    return { error_source: "sort_keys", order: [] };
  }
  const keys = asArr(params.keys).map((k) => asObj(k));
  const order = keys
    .map((key, index) => ({ key, index }))
    .sort((a, b) => a.key.kind === "num" && b.key.kind === "num"
      ? Number(a.key.text) - Number(b.key.text)
      : pyCompare(String(a.key.text), String(b.key.text)))
    .map((row) => row.index);
  const hashErrors = asArr(params.hash_errors);
  for (const index of order) {
    if (hashErrors[index] === true) {
      return { error_source: `hash:${index}`, order };
    }
  }
  return { error_source: null, order };
}

// --- plugin scaffold ------------------------------------------------

function pluginScaffoldOp(params: Obj): Obj {
  if (params.name_error === true) {
    return { error_source: "name", actions: [], fallback: false };
  }
  const actions: string[] = [];
  const chars = asArr(params.chars);
  for (let index = 0; index < chars.length; index += 1) {
    const ch = asObj(chars[index]);
    if (ch.error === true) {
      return { error_source: `char:${index}`, actions, fallback: false };
    }
    actions.push(
      ch.alnum === true || ch.dash === true || ch.underscore === true
        ? "keep"
        : "dash",
    );
  }
  return {
    error_source: null, actions, fallback: actions.length === 0,
  };
}

// --- plugin validate ------------------------------------------------

function pluginValidateOp(params: Obj): Obj {
  const problems: Obj[] = [];
  const fields = asArr(params.fields);
  for (let index = 0; index < fields.length; index += 1) {
    const field = asObj(fields[index]);
    if (field.error === true) {
      return { error_source: `field:${index}`, problems, ok: false };
    }
    if (field.present !== true) {
      problems.push({ code: "missing_field", index });
    }
  }
  const manifestState = String(params.manifest_state ?? "");
  if (manifestState === "other_error") {
    return { error_source: "manifest", problems, ok: false };
  }
  if (manifestState === "skill_error") {
    problems.push({ code: "manifest_error" });
  }
  if (params.tests_error === true) {
    return { error_source: "tests", problems, ok: false };
  }
  if (params.tests_present !== true) {
    problems.push({ code: "missing_tests" });
  }
  return {
    error_source: null, problems, ok: problems.length === 0,
    manifest_present: manifestState === "ok",
  };
}

// --- email attachment meta ------------------------------------------

function emailMetaOp(params: Obj): Obj {
  if (params.message_error === true) {
    return { error_source: "message_get", selected: [] };
  }
  if (params.attachments_error === true) {
    return { error_source: "attachments_iter", selected: [] };
  }
  const selected: Obj[] = [];
  const items = asArr(params.items);
  for (let index = 0; index < items.length; index += 1) {
    const item = asObj(items[index]);
    if (item.error !== null && item.error !== undefined) {
      return {
        error_source: `item:${index}:${String(item.error)}`,
        selected,
      };
    }
    if (item.is_dict !== true || item.filename_truthy !== true) {
      continue;
    }
    selected.push({
      index,
      filename_take: Math.min(Number(item.filename_len ?? 0), 200),
      mime_source: item.mime_truthy === true
        ? "mime"
        : item.mime_type_truthy === true
          ? "mime_type"
          : "empty",
      size: String(item.size ?? "0"),
    });
  }
  return { error_source: null, selected };
}

// --- calendar conflicts ---------------------------------------------

function calendarConflictsOp(params: Obj): Obj {
  if (params.end_error === true) {
    return { error_source: "end_truthiness", conflicts: [] };
  }
  const conflicts: number[] = [];
  const events = asArr(params.events);
  for (let index = 0; index < events.length; index += 1) {
    const event = asObj(events[index]);
    if (event.error !== null && event.error !== undefined) {
      return {
        error_source: `event:${index}:${String(event.error)}`,
        conflicts,
      };
    }
    if (event.start_none === true) continue;
    if (event.cmp1 === true && event.cmp2 === true) {
      conflicts.push(index);
    }
  }
  return { error_source: null, conflicts };
}

// --- dispatch -------------------------------------------------------

export interface SuggestCRequest {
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

export function dispatchSuggestC(
  request: SuggestCRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.suggest_c_space_id);
  switch (request.method) {
    case "bundle_verify":
      return bundleVerifyOp(params);
    case "member_checksums":
      return memberChecksumsOp(params);
    case "plugin_scaffold":
      return pluginScaffoldOp(params);
    case "plugin_validate":
      return pluginValidateOp(params);
    case "email_meta":
      return emailMetaOp(params);
    case "calendar_conflicts":
      return calendarConflictsOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown suggest-C method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SuggestCRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSuggestC(request),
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
