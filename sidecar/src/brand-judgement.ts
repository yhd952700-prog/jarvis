// Brand judgement core: the deterministic verdicts
// behind src/brand.py -- workspace-settings
// dict-or-empty selection, workspace-name whitespace
// collapse + empty/cap validation, custom/default
// name-source + customized + lockup-form selection,
// and the english-name choice when renaming. The
// former Python judgement is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python keeps the file/JSON probes and
// the atomic write, passing typed facts only
// (per-codepoint whitespace classes, truthiness /
// equality probe booleans, error-kind codes, cap
// facts); workspace names and factory defaults
// never cross, they are refilled locally from the
// segment / source verdicts returned here. A probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order. A
// core outage fails closed and no brand verdict is
// fabricated.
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
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own workspace
// brand model, moved here verbatim. Quirks
// preserved: a missing/corrupt/non-dict settings
// file selects the empty settings (factory
// defaults), only OSError/ValueError load failures
// are swallowed that way and any other probe
// failure propagates; name cleaning collapses
// every whitespace run to one space and strips the
// ends before the empty check and the codepoint
// cap check, in that order; a falsy custom name
// falls back to the factory default while
// customized tracks either custom value being
// truthy; equal english/chinese names render the
// lockup once; a missing or blank english name on
// rename reuses the cleaned chinese name. The cap
// comparison keeps Python semantics for bool/int/
// float caps (NaN and +inf never exceed, -inf
// always exceeds) and a non-numeric cap raises
// only after the empty check. Narrowing
// registered: non-standard operands (evil
// truthiness/str/strip/equality/get probes, str
// subclasses overriding split) keep their Python
// probes locally in the old order and this core
// selects the error source / verdict for the
// extracted facts; probe side-effect interleaving
// for such operands may differ because facts are
// probed before the verdict call; module-global
// monkeypatch surfaces (BRAND_NAME_EN/ZH,
// BRAND_CATEGORY) refill locally and never cross.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the workspace brand is
// owner-global; Space binding lives in the
// gateway layer and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BrandCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BrandCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BrandCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

function loadSettingsOp(params: Record<string, unknown>): Verdict {
  const kind = Number(params.error_kind ?? 0);
  if (kind === 1 || kind === 2) return { action: "empty" };
  if (kind !== 0) return raiseSource("load_probe");
  return { action: params.is_dict === true ? "use" : "empty" };
}

function cleanSegments(classes: unknown[]): [number, number][] {
  // Tokens: non-whitespace runs joined by single
  // collapsed spaces; end spaces stripped. Mirrors
  // " ".join(value.split()) segment selection.
  const tokens: [number, number][] = [];
  let i = 0;
  while (i < classes.length) {
    if (Number(classes[i]) === 1) {
      tokens.push([-1, -1]);
      while (i < classes.length && Number(classes[i]) === 1) i += 1;
    } else {
      const start = i;
      while (i < classes.length && Number(classes[i]) !== 1) i += 1;
      tokens.push([start, i]);
    }
  }
  while (tokens.length && tokens[0][0] === -1) tokens.shift();
  while (tokens.length && tokens[tokens.length - 1][0] === -1) {
    tokens.pop();
  }
  return tokens;
}

function cleanNameOp(params: Record<string, unknown>): Verdict {
  if (params.is_str !== true) return { action: "not_text" };
  if (params.error_source) return raiseSource(params.error_source);
  const segments = cleanSegments(asArr(params.classes));
  const cleanedLength = segments.reduce(
    (sum, [start, end]) => sum + (start === -1 ? 1 : end - start),
    0,
  );
  if (cleanedLength === 0) return { action: "empty" };
  const cap = asObj(params.max_len);
  switch (cap.kind) {
    case "int":
    case "bool":
    case "float":
      return cleanedLength > Number(cap.value)
        ? { action: "too_long" }
        : { action: "clean", segments };
    case "nan":
    case "pos_inf":
      return { action: "clean", segments };
    case "neg_inf":
      return { action: "too_long" };
    default:
      return raiseSource("max_len_probe");
  }
}

function resolveOp(params: Record<string, unknown>): Verdict {
  const zh = asObj(params.zh);
  if (zh.error) return raiseSource(zh.error);
  if (zh.str_error) return raiseSource(zh.str_error);
  const en = asObj(params.en);
  if (en.error) return raiseSource(en.error);
  if (en.str_error) return raiseSource(en.str_error);
  const customized = asObj(params.customized);
  if (customized.error) return raiseSource(customized.error);
  const eq = asObj(params.eq);
  if (eq.error) return raiseSource(eq.error);
  return {
    action: "resolved",
    zh_custom: zh.truthy === true,
    en_custom: en.truthy === true,
    customized: customized.truthy === true,
    lockup_single: eq.eq === true,
  };
}

function setEnChoiceOp(params: Record<string, unknown>): Verdict {
  if (params.is_none === true) return { action: "use_zh" };
  if (params.error) return raiseSource(params.error);
  return { action: params.truthy === true ? "clean_en" : "use_zh" };
}

export interface BrandRequest {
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

export function dispatchBrand(
  request: BrandRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.brand_space_id);
  switch (request.method) {
    case "brand_judgement":
      switch (params.phase) {
        case "load_settings":
          return loadSettingsOp(params);
        case "clean_name":
          return cleanNameOp(params);
        case "resolve":
          return resolveOp(params);
        case "set_en_choice":
          return setEnChoiceOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown brand phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown brand method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as BrandRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchBrand(request) }),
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
