// Business card judgement core: the deterministic
// verdicts behind src/office/business_card.py --
// OCR-text field selection (label assignment order
// and overwrite, email/phone dedup and phone shape
// gates, first website, org/title/name selection,
// warnings), vCard 3.0 row selection, and vCard
// parse key mapping with the FN gate. The former
// Python judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order, extracting
// typed facts only: presence/truthiness booleans,
// lengths, digit counts and identity indices. Card
// text, names, phones, emails, websites, addresses
// and vCard values never cross IPC and are refilled
// locally; regex extraction, unescaping and escaping
// stay Python probe/executor work. A core outage
// fails closed: no verdict is fabricated.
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
// Python truthiness/regex/string probes and
// exception formatting stay Python; only their
// typed facts enter IPC. Quirks preserved: label
// assignment overwrites across lines (last wins,
// empty value still counts as set), the email
// list-comprehension dedup filters against the
// pre-line list (duplicates within one line are
// kept), phone dedup is against the live list,
// org selection requires no colon while title
// selection is the elif branch, and a vCard FN
// with an empty value still fails the FN gate.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: business card calls carry no Space of
// their own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BusinessCardCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BusinessCardCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BusinessCardCoreError(reason, message, params);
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

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `business card fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `business card fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `business card fact ${key} is not a count`);
  }
  return value;
}

function indexFact(value: unknown, key: string): number {
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < -1) {
    return fail(
      "bad_facts", `business card fact ${key} is not an index`);
  }
  return value;
}

function indexArr(value: unknown, key: string): number[] {
  return asArr(value).map((entry) => indexFact(entry, key));
}

// Label fields in legacy _LABELS order, with the
// label count probed per field.
const LABEL_FIELDS = ["name", "org", "title", "address"] as const;

function judgeParseText(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "raw_nonempty")) {
    return { action: "refuse_empty" };
  }
  const lines = asArr(params.lines).map(asObj);
  const fields: Record<string, number> = {
    name: -1, org: -1, title: -1, address: -1,
  };
  let emails: number[] = [];
  const phones: number[] = [];
  let website = -1;
  for (const line of lines) {
    const hasColon = boolFact(line, "has_fullwidth_colon")
      || boolFact(line, "has_colon");
    const labels = asArr(line.labels).map(asObj);
    if (labels.length !== LABEL_FIELDS.length) {
      return fail(
        "bad_facts", "business card label facts malformed");
    }
    for (let f = 0; f < LABEL_FIELDS.length; f += 1) {
      const candidates = asArr(labels[f].candidates).map(asObj);
      for (const candidate of candidates) {
        if (boolFact(candidate, "starts") && hasColon) {
          fields[LABEL_FIELDS[f]] = indexFact(
            candidate.value_index, "value_index");
        }
      }
    }
    // Legacy list comprehension filters against the
    // pre-extension list: duplicates within one line
    // survive, duplicates of earlier lines do not.
    const before = emails;
    const fresh = indexArr(line.emails, "emails")
      .filter((entry) => !before.includes(entry));
    emails = emails.concat(fresh);
    const site = indexFact(line.website_index, "website_index");
    if (website === -1 && site !== -1) website = site;
    for (const rawPhone of asArr(line.phones)) {
      const phone = asObj(rawPhone);
      const digits = intFact(phone, "digits_len");
      const index = indexFact(phone.index, "phone_index");
      if (digits >= 7 && digits <= 15
          && !phones.includes(index)
          && (digits >= 11
            || boolFact(phone, "has_space")
            || boolFact(phone, "has_hyphen")
            || boolFact(phone, "has_plus"))) {
        phones.push(index);
      }
    }
  }
  for (const line of lines) {
    const lineIndex = indexFact(line.value_index, "value_index");
    if (fields.org === -1
        && boolFact(line, "org_hint")
        && !boolFact(line, "has_fullwidth_colon")
        && !boolFact(line, "has_colon")) {
      fields.org = lineIndex;
    } else if (fields.title === -1
        && boolFact(line, "title_hint")
        && intFact(line, "len") <= 20
        && !boolFact(line, "has_email")) {
      fields.title = lineIndex;
    }
  }
  if (fields.name === -1) {
    for (const line of lines) {
      const lineIndex = indexFact(line.value_index, "value_index");
      if (intFact(line, "len") <= 12
          && !boolFact(line, "has_digit")
          && !boolFact(line, "has_at")
          && !boolFact(line, "has_fullwidth_colon")
          && !boolFact(line, "has_colon")
          && lineIndex !== fields.org
          && lineIndex !== fields.title) {
        fields.name = lineIndex;
        break;
      }
    }
  }
  const warnings: string[] = [];
  if (fields.name === -1) warnings.push("name_missing");
  if (phones.length === 0 && emails.length === 0) {
    warnings.push("contact_missing");
  }
  return {
    action: "ok",
    name: fields.name,
    org: fields.org,
    title: fields.title,
    address: fields.address,
    phones,
    emails,
    website,
    warnings,
  };
}

function judgeToVcard(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "name_nonempty")) {
    return { action: "refuse_name" };
  }
  const rows: string[] = ["begin", "version", "fn"];
  const org = nullableBoolFact(params, "org_present");
  const title = nullableBoolFact(params, "title_present");
  const website = nullableBoolFact(params, "website_present");
  const address = nullableBoolFact(params, "address_present");
  if (org === null || title === null
      || website === null || address === null) {
    return fail(
      "bad_facts", "business card vcard facts missing");
  }
  if (org) rows.push("org");
  if (title) rows.push("title");
  const phoneCount = intFact(params, "phone_count");
  const emailCount = intFact(params, "email_count");
  for (let i = 0; i < phoneCount; i += 1) rows.push("tel");
  for (let i = 0; i < emailCount; i += 1) rows.push("email");
  if (website) rows.push("url");
  if (address) rows.push("adr");
  rows.push("end");
  return { action: "ok", rows };
}

// vCard key codes probed by the adapter:
// 0 FN, 1 ORG, 2 TITLE, 3 TEL, 4 EMAIL, 5 URL,
// 6 ADR, 7 other.
function judgeParseVcard(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "has_begin")
      || !boolFact(params, "has_end")) {
    return { action: "refuse_not_vcard" };
  }
  let name = -1;
  let nameNonempty = false;
  let org = -1;
  let title = -1;
  let address = -1;
  let website = -1;
  const phones: number[] = [];
  const emails: number[] = [];
  for (const rawLine of asArr(params.lines)) {
    const line = asObj(rawLine);
    if (!boolFact(line, "has_colon")) continue;
    const keyCode = intFact(line, "key_code");
    const valueIndex = indexFact(line.value_index, "value_index");
    switch (keyCode) {
      case 0:
        name = valueIndex;
        nameNonempty = boolFact(line, "value_nonempty");
        break;
      case 1:
        org = valueIndex;
        break;
      case 2:
        title = valueIndex;
        break;
      case 3:
        phones.push(valueIndex);
        break;
      case 4:
        emails.push(valueIndex);
        break;
      case 5:
        website = valueIndex;
        break;
      case 6:
        address = intFact(line, "adr_part_count") > 0
          ? indexFact(line.adr_joined_index, "adr_joined_index")
          : -1;
        break;
      default:
        break;
    }
  }
  if (name === -1 || !nameNonempty) {
    return { action: "refuse_missing_fn" };
  }
  return {
    action: "ok",
    name, org, title, address, phones, emails, website,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "business_card") {
    return fail(
      "unknown_method",
      `unknown business card method: ${method}`);
  }
  switch (params.phase) {
    case "parse_text":
      return judgeParseText(params);
    case "to_vcard":
      return judgeToVcard(params);
    case "parse_vcard":
      return judgeParseVcard(params);
    default:
      return fail(
        "unknown_phase",
        `unknown business card phase: ${String(params.phase)}`);
  }
}

export interface BusinessCardRequest {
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

export function dispatchBusinessCard(
  request: BusinessCardRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.business_card_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BusinessCardRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBusinessCard(request),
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
