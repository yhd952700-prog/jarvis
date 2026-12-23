// Adapter catalog judgement core: the deterministic
// verdicts behind
// src/integrations/adapter_contract.py
// adapter_catalog -- the adapter/provider service
// union, dedupe and sort, display-name fallback,
// adapter module derivation, write-method count
// selection, auth-method metadata/declared
// precedence, default-scopes selection, connect
// path precedence (multifield > oauth > api-key)
// and the catalog counts. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes staged in the legacy
// order (upstream import, coverage report,
// registered table, registry key iteration, then
// per service in sorted order: meta/class gets,
// display truthiness, class truthiness at the
// module/write/auth points, auth get and declared
// probe, scopes, oauth field probe, upstream
// membership, second oauth probe only when the
// connect verdict needs it, channel; finally the
// count probes) and extracts typed facts only.
// Service ids are public registry constants and
// cross IPC so this core owns union/sort/title;
// display names, class names, auth values, scope
// values and report values never cross and are
// refilled locally. A core outage fails closed:
// no catalog verdict is fabricated. Cold path
// only: connect-apps catalog route.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own catalog
// contract, moved here verbatim, including the
// multifield connect table (wordpress/slack).
// Quirks preserved: overlapping services listed
// once, display fallback is the title-cased
// service id with underscores spaced, a falsy
// adapter class yields no module and zero write
// methods, declared auth is only consulted when
// metadata auth is falsy and a class exists,
// oauth is probed once for the field and again
// for the connect path unless multifield wins,
// probe errors raise only where legacy raised
// them, in legacy order. Registered narrowing:
// registry keys are str constants; a non-str
// service id fails closed with TypeError here
// instead of legacy sorted/replace behaviour,
// and str-subclass eq/hash/title overrides are
// not honoured (exact stored value).
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the catalog is owner-global and
// travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class AdapterCatalogCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "AdapterCatalogCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new AdapterCatalogCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail("bad_facts", "adapter catalog error_source is not a string");
  }
  return value;
}

function raiseVerdict(source: string, extra: Verdict = {}): Verdict {
  return { action: "raise", source, ...extra };
}

function boolFact(
  params: Record<string, unknown>, key: string,
): boolean {
  const value = params[key];
  if (typeof value !== "boolean") {
    return fail("bad_facts", `adapter catalog fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  params: Record<string, unknown>, key: string,
): number {
  const value = params[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("bad_facts", `adapter catalog fact ${key} is not an integer`);
  }
  return value;
}

function serviceId(params: Record<string, unknown>): string {
  const value = params.service_id;
  if (typeof value !== "string") {
    return fail("bad_facts", "adapter catalog service_id is not a string");
  }
  return value;
}

// CPython str ordering is by code point; JS string
// comparison is by UTF-16 code unit and disagrees
// for astral characters against U+E000..U+FFFF.
function compareCodePoints(a: string, b: string): number {
  const ai = Array.from(a);
  const bi = Array.from(b);
  const shared = Math.min(ai.length, bi.length);
  for (let i = 0; i < shared; i += 1) {
    const diff = (ai[i].codePointAt(0) ?? 0) - (bi[i].codePointAt(0) ?? 0);
    if (diff !== 0) return diff;
  }
  return ai.length - bi.length;
}

// CPython str.title(): a cased letter following a
// non-letter is titlecased, other cased letters
// are lowercased. Approximated with Unicode
// letter/cased property escapes.
function titleCase(text: string): string {
  let out = "";
  let prevIsLetter = false;
  for (const ch of text) {
    if (/^\p{L}$/u.test(ch)) {
      out += prevIsLetter ? ch.toLowerCase() : ch.toUpperCase();
      prevIsLetter = true;
    } else {
      out += ch;
      prevIsLetter = false;
    }
  }
  return out;
}

const MULTIFIELD_CONNECT: Record<string, string> = {
  wordpress: "connect-wordpress",
  slack: "connect-slack",
};

function selectPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const seen = new Set<string>();
  const ids: string[] = [];
  for (const field of ["adapter_keys", "provider_keys"]) {
    const keys = params[field];
    if (!Array.isArray(keys)) {
      return fail("bad_facts", `adapter catalog ${field} is not a list`);
    }
    for (const raw of keys) {
      const fact = asObj(raw);
      if (fact.kind !== "str" || typeof fact.value !== "string") {
        return raiseVerdict("key_type", {
          type_name: typeof fact.type_name === "string"
            ? fact.type_name : "object",
        });
      }
      if (!seen.has(fact.value)) {
        seen.add(fact.value);
        ids.push(fact.value);
      }
    }
  }
  ids.sort(compareCodePoints);
  return { action: "select", service_ids: ids };
}

function connectPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const sid = serviceId(params);
  const multifield = MULTIFIELD_CONNECT[sid];
  if (multifield !== undefined) {
    return {
      action: "connect", need_oauth2: false, connect_path: multifield,
    };
  }
  return { action: "connect", need_oauth2: true, connect_path: null };
}

function servicePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const sid = serviceId(params);
  const displayTruthy = boolFact(params, "display_truthy");
  const classModule = boolFact(params, "class_truthy_module");
  const classWrite = boolFact(params, "class_truthy_write");
  const authTruthy = boolFact(params, "auth_truthy");
  const classAuth = boolFact(params, "class_truthy_auth");
  const declaredPresent = boolFact(params, "declared_present");
  const scopesTruthy = boolFact(params, "scopes_truthy");
  const upstream = boolFact(params, "upstream_verifiable");
  const channel = boolFact(params, "channel");
  let writeMethods = 0;
  if (classWrite) writeMethods = intFact(params, "write_count");
  const multifield = MULTIFIELD_CONNECT[sid];
  let connectPath: string;
  if (multifield !== undefined) {
    connectPath = multifield;
  } else if (boolFact(params, "oauth2_truthy")) {
    connectPath = "oauth";
  } else {
    connectPath = "connect-api-key";
  }
  return {
    action: "service",
    display_source: displayTruthy ? "meta" : "fallback",
    display_fallback: displayTruthy
      ? null : titleCase(sid.replaceAll("_", " ")),
    adapter_module: classModule
      ? `src.integrations.${sid}_adapter` : null,
    write_methods: writeMethods,
    auth_source: authTruthy
      ? "meta"
      : (classAuth && declaredPresent ? "declared" : "none"),
    scopes_source: scopesTruthy ? "meta" : "empty",
    connect_path: connectPath,
    upstream_verifiable: upstream,
    channel,
  };
}

function finalPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  return {
    action: "final",
    service_count: intFact(params, "service_count"),
    adapter_count: intFact(params, "adapter_count"),
    provider_count: intFact(params, "provider_count"),
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "adapter_catalog") {
    return fail(
      "unknown_method", `unknown adapter catalog method: ${method}`);
  }
  switch (params.phase) {
    case "select":
      return selectPhase(params);
    case "connect":
      return connectPhase(params);
    case "service":
      return servicePhase(params);
    case "final":
      return finalPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown adapter catalog phase: ${String(params.phase)}`,
      );
  }
}

export interface AdapterCatalogRequest {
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

export function dispatchAdapterCatalog(
  request: AdapterCatalogRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.adapter_catalog_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AdapterCatalogRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAdapterCatalog(request),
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
