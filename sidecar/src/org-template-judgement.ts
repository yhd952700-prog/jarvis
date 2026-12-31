// Org template validation judgement core: the
// deterministic verdicts behind importing, creating,
// copying and patching an org architecture template
// -- payload kind and schema version, template name
// and root presence, recursive node depth, node key
// shape and duplicates, node name cleaning, sibling
// casefold duplicates, node kind set, description
// cleaning, children shape, node-count cap, and the
// industry/description/version/sort tail, in the
// deleted Python evaluation order. This core stores
// nothing and reads nothing -- Python keeps template
// and node names, descriptions and industry text
// and passes typed facts only (lengths, character-
// class first indices, equality tokens for keys and
// folded sibling names, capped enum candidates);
// original text never crosses IPC, and the cleaned
// template plus deny messages are refilled locally.
// Templates are human-only cold paths; applying a
// template is a separate write the owner triggers.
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
// in src/gateway/org_templates.py _validate_payload
// / _canonical_node / _clean_name / _clean_text):
// the rules are JARVIS's own judgement, moved here
// verbatim so template validation has ONE
// authority; the Python copy is deleted. Quirks
// preserved: cleaned names keep surrounding space
// (only the empty check strips), sibling duplicate
// folding uses the unstripped name, kind is stripped
// but NOT lowercased, schema_version goes through
// Python int() so 1.9 and "1" pass, the node-count
// cap is judged only after the whole tree, the
// industry/description/version/sort tail is judged
// after the tree, and conversion/probe errors
// captured by the Python adapter replay in the old
// evaluation order. Sidecar unavailable fails
// closed in Python: no template verdict is
// fabricated and nothing is stored.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: org template validation is owner-global at
// this seam and travels under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OrgTemplateCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OrgTemplateCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OrgTemplateCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const ORG_KINDS = new Set([
  "company",
  "business_unit",
  "branch",
  "department",
  "team",
  "position",
]);
const MAX_NAME = 200;
const MAX_DESCRIPTION = 2000;
const MAX_TEMPLATE_NODES = 200;
const MAX_TEMPLATE_DEPTH = 16;

function replayOrNull(fact: Obj, key: string): Obj | null {
  const ref = fact[key];
  return typeof ref === "number" && Number.isInteger(ref) && ref >= 0
    ? { outcome: "replay", ref }
    : null;
}

function unsafeCode(
  fact: Obj, controlCode: string, surrogateCode: string,
): string | null {
  const control = typeof fact.first_control === "number"
    ? fact.first_control : -1;
  const surrogate = typeof fact.first_surrogate === "number"
    ? fact.first_surrogate : -1;
  if (control < 0 && surrogate < 0) return null;
  if (surrogate < 0) return controlCode;
  if (control < 0) return surrogateCode;
  return control < surrogate ? controlCode : surrogateCode;
}

// Name cleaning verdict (deleted _clean_name order:
// unsafe scan, newline/tab, stripped-empty, length).
// Returns a verdict object or null when the name is
// clean; `where`/`index` let Python refill the exact
// deny message locally.
function nameVerdict(
  raw: unknown, where: string, index?: number,
): Obj | null {
  const fact = asObj(raw);
  const at = index === undefined ? { where } : { where, index };
  const replay = replayOrNull(fact, "ref");
  if (replay) return { ...replay, ...at, wrap: "name" };
  const unsafe = unsafeCode(fact, "name_control", "name_surrogate");
  if (unsafe) return { outcome: "invalid", code: unsafe, ...at };
  if (fact.has_newline_tab === true) {
    return { outcome: "invalid", code: "name_newline", ...at };
  }
  if (fact.stripped_empty === true) {
    return { outcome: "invalid", code: "name_empty", ...at };
  }
  if (typeof fact.length === "number" && fact.length > MAX_NAME) {
    return { outcome: "invalid", code: "name_too_long", ...at };
  }
  return null;
}

// Text cleaning verdict (deleted _clean_text order:
// stripped length cap first, then unsafe scan).
function textVerdict(
  raw: unknown, limit: number, where: string, index?: number,
): Obj | null {
  const fact = asObj(raw);
  const at = index === undefined ? { where } : { where, index };
  const replay = replayOrNull(fact, "ref");
  if (replay) return { ...replay, ...at, wrap: "raw" };
  if (typeof fact.length === "number" && fact.length > limit) {
    return { outcome: "invalid", code: "text_too_long", ...at };
  }
  const unsafe = unsafeCode(fact, "text_control", "text_surrogate");
  if (unsafe) return { outcome: "invalid", code: unsafe, ...at };
  return null;
}

function validateName(params: Obj): Obj {
  return nameVerdict(params.fact, "name") ?? { outcome: "ok" };
}

function validateText(params: Obj): Obj {
  const limit = typeof params.limit === "number" ? params.limit : 0;
  return textVerdict(params.fact, limit, "text") ?? { outcome: "ok" };
}

function validatePayload(params: Obj): Obj {
  if (params.payload_is_dict !== true) {
    return { outcome: "invalid", code: "payload_not_dict" };
  }
  const kindReplay = replayOrNull(params, "kind_ref");
  if (kindReplay) return { ...kindReplay, wrap: "raw" };
  if (params.kind_ok !== true) {
    return { outcome: "invalid", code: "kind_invalid" };
  }
  const schema = asObj(params.schema);
  if (schema.outcome === "caught") {
    return { outcome: "invalid", code: "schema_missing" };
  }
  if (schema.outcome === "replay") {
    const replay = replayOrNull(schema, "ref");
    if (replay) return { ...replay, wrap: "raw" };
    return { outcome: "invalid", code: "schema_missing" };
  }
  if (schema.value !== 1) {
    return { outcome: "invalid", code: "schema_version" };
  }
  const templateReplay = replayOrNull(params, "template_ref");
  if (templateReplay) return { ...templateReplay, wrap: "raw" };
  if (params.template_is_dict !== true) {
    return { outcome: "invalid", code: "template_missing" };
  }
  const nameGet = replayOrNull(params, "template_name_get_ref");
  if (nameGet) return { ...nameGet, wrap: "raw" };
  const templateName = nameVerdict(
    params.template_name, "template_name");
  if (templateName) return templateName;
  const rootReplay = replayOrNull(params, "root_ref");
  if (rootReplay) return { ...rootReplay, wrap: "raw" };
  if (params.root_is_dict !== true) {
    return { outcome: "invalid", code: "root_missing" };
  }
  const nodes = Array.isArray(params.nodes) ? params.nodes : null;
  if (nodes === null) fail("nodes_missing", "unknown org template nodes");
  const seenKeys = new Set<number>();
  const seenSiblings = new Set<string>();
  let index = -1;
  for (const raw of nodes) {
    index += 1;
    const fact = asObj(raw);
    const iterReplay = replayOrNull(fact, "iter_ref");
    if (iterReplay) return { ...iterReplay, wrap: "raw", index };
    if (typeof fact.depth === "number"
        && fact.depth > MAX_TEMPLATE_DEPTH) {
      return { outcome: "invalid", code: "depth_exceeded", index };
    }
    if (fact.is_dict !== true) {
      return { outcome: "invalid", code: "node_not_dict", index };
    }
    const keyReplay = replayOrNull(fact, "key_ref");
    if (keyReplay) return { ...keyReplay, wrap: "raw", index };
    const keyLen = typeof fact.key_len === "number" ? fact.key_len : 0;
    if (keyLen < 1 || keyLen > 64
        || fact.key_first_alnum !== true
        || fact.key_rest_ok !== true) {
      return { outcome: "invalid", code: "key_invalid", index };
    }
    const keyToken = typeof fact.key_token === "number"
      ? fact.key_token : 0;
    if (seenKeys.has(keyToken)) {
      return { outcome: "invalid", code: "key_duplicate", index };
    }
    seenKeys.add(keyToken);
    const nameGetReplay = replayOrNull(fact, "name_get_ref");
    if (nameGetReplay) return { ...nameGetReplay, wrap: "raw", index };
    const name = nameVerdict(fact.name, "node_name", index);
    if (name) return name;
    const siblingKey = `${String(fact.sibling_group)}:`
      + `${String(fact.name_token)}`;
    if (seenSiblings.has(siblingKey)) {
      return { outcome: "invalid", code: "sibling_duplicate", index };
    }
    seenSiblings.add(siblingKey);
    const kindGet = replayOrNull(fact, "kind_get_ref");
    if (kindGet) return { ...kindGet, wrap: "raw", index };
    const kindConv = replayOrNull(fact, "kind_conv_ref");
    if (kindConv) return { ...kindConv, wrap: "raw", index };
    if (typeof fact.kind_value !== "string"
        || !ORG_KINDS.has(fact.kind_value)) {
      return { outcome: "invalid", code: "node_kind_invalid", index };
    }
    const descGet = replayOrNull(fact, "desc_get_ref");
    if (descGet) return { ...descGet, wrap: "raw", index };
    const description = textVerdict(
      fact.description, MAX_DESCRIPTION, "node_description", index);
    if (description) return description;
    const childrenReplay = replayOrNull(fact, "children_ref");
    if (childrenReplay) {
      return { ...childrenReplay, wrap: "raw", index };
    }
    if (fact.children_is_list !== true) {
      return { outcome: "invalid", code: "children_not_list", index };
    }
  }
  if (seenKeys.size > MAX_TEMPLATE_NODES) {
    return { outcome: "invalid", code: "too_many_nodes" };
  }
  const tail = asObj(params.tail);
  const tailKey = replayOrNull(tail, "template_key_ref");
  if (tailKey) return { ...tailKey, wrap: "raw" };
  const industryGet = replayOrNull(tail, "industry_get_ref");
  if (industryGet) return { ...industryGet, wrap: "raw" };
  const industry = textVerdict(tail.industry, 80, "industry");
  if (industry) return industry;
  const descGet = replayOrNull(tail, "description_get_ref");
  if (descGet) return { ...descGet, wrap: "raw" };
  const description = textVerdict(
    tail.description, MAX_DESCRIPTION, "template_description");
  if (description) return description;
  const versionReplay = replayOrNull(tail, "version_ref");
  if (versionReplay) return { ...versionReplay, wrap: "raw" };
  const sortReplay = replayOrNull(tail, "sort_ref");
  if (sortReplay) return { ...sortReplay, wrap: "raw" };
  return { outcome: "ok" };
}

export interface OrgTemplateRequest {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchOrgTemplate(
  request: OrgTemplateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.org_template_space_id);
  switch (request.method) {
    case "validate_payload":
      return validatePayload(params);
    case "validate_name":
      return validateName(params);
    case "validate_text":
      return validateText(params);
    default:
      return fail(
        "unknown_method",
        `unknown org template method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OrgTemplateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOrgTemplate(request),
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
