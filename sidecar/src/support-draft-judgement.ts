// Support draft judgement core: the deterministic
// verdicts behind src/ai/support_draft.py -- the
// Space-required gate, the customer-message
// non-empty gate, the model-vs-template draft
// mode with the empty-model gate, truncation
// lengths with tier/status, ledger corruption
// classification, list row inclusion, the
// approve/reject/send transition gates and the
// send gate in the old order (sender before
// Space), all in the old check order. The former
// Python judgement is deleted; this core is the
// ONE authority. It stores nothing and reads
// nothing -- Python probes staged in the old
// order, extracting typed facts only:
// stripped-text lengths, presence booleans,
// status codes, row match booleans and ledger
// shape codes. Space, channel, customer,
// message, draft text, draft id and status text
// never cross IPC and are refilled locally; file
// IO, uuid, model/sender callables stay Python
// executor work. Auto-reply direct-send stays
// forbidden: a created draft is always
// pending_approval and send requires approved.
// A core outage fails closed: no verdict is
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
// Python strip/truthiness/equality probes stay
// Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain records
// with integer lengths/codes and boolean row
// facts. Quirks preserved: send refuses a
// missing sender before an empty Space, an
// empty edited_text means no edit, a falsy
// channel defaults to manual, and the first
// matching draft row wins a transition.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: drafts are bound to a Space, so
// calls travel under that Space envelope
// (global_legacy only for the empty-Space
// refusal and the unbound ledger-shape phase); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SupportDraftCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SupportDraftCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SupportDraftCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Fact = Record<string, unknown>;

function asObj(value: unknown): Fact {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Fact)
    : {};
}

function boolFact(fact: Fact, key: string): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `support draft fact ${key} is not boolean`);
  }
  return value;
}

function intFact(fact: Fact, key: string): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail(
      "bad_facts", `support draft fact ${key} is not an integer`);
  }
  return value;
}

function rowsFact(params: Fact): Fact[] {
  const value = params.rows;
  if (!Array.isArray(value)) {
    return fail("bad_facts", "support draft fact rows is not an array");
  }
  return value.map(asObj);
}

function spaceGate(params: Fact): boolean {
  return intFact(params, "space_len") > 0;
}

const STATUS_PENDING = 0;
const STATUS_APPROVED = 1;
const STATUS_NAMES = [
  "pending_approval", "approved", "rejected", "sent",
];
const CHANNEL_LIMIT = 40;
const CUSTOMER_LIMIT = 80;
const TEXT_LIMIT = 4000;
const TEMPLATE_MSG_LIMIT = 120;

function judgeSpace(params: Fact): Verdict {
  return spaceGate(params)
    ? { action: "ok" } : { action: "raise_space" };
}

function judgeCreateGate(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const msgLen = intFact(params, "msg_len");
  if (msgLen === 0) return { action: "raise_empty_message" };
  return {
    action: boolFact(params, "model_present") ? "model" : "template",
    template_msg_len: Math.min(msgLen, TEMPLATE_MSG_LIMIT),
  };
}

function judgeCreateFinal(params: Fact): Verdict {
  const mode = intFact(params, "mode_code");
  if (mode !== 0 && mode !== 1) {
    return fail("bad_facts", "support draft mode_code out of range");
  }
  const textLen = intFact(params, "text_len");
  if (textLen === 0) return { action: "raise_empty_model" };
  return {
    action: "create",
    tier: mode === 0 ? "model-gateway" : "template",
    status: STATUS_NAMES[STATUS_PENDING],
    channel_default: !boolFact(params, "channel_present"),
    channel_len: Math.min(
      intFact(params, "channel_len"), CHANNEL_LIMIT),
    customer_len: Math.min(
      intFact(params, "customer_len"), CUSTOMER_LIMIT),
    message_len: Math.min(
      intFact(params, "msg_len"), TEXT_LIMIT),
    draft_len: Math.min(textLen, TEXT_LIMIT),
  };
}

function judgeLoad(params: Fact): Verdict {
  // file_state: 0 missing, 1 unreadable, 2 read.
  const fileState = intFact(params, "file_state");
  if (fileState === 0) return { action: "empty" };
  if (fileState === 1) return { action: "raise_unreadable" };
  if (!boolFact(params, "json_ok")) return { action: "raise_json" };
  if (!boolFact(params, "root_is_dict")) {
    return { action: "raise_root" };
  }
  // drafts_state: 0 absent, 1 list, 2 other.
  if (intFact(params, "drafts_state") === 2) {
    return { action: "raise_drafts" };
  }
  return { action: "ok" };
}

function judgeList(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const filter = boolFact(params, "status_filter_present");
  const indices: number[] = [];
  rowsFact(params).forEach((row, index) => {
    if (!boolFact(row, "space_match")) return;
    if (filter && !boolFact(row, "status_match")) return;
    indices.push(index);
  });
  return { action: "ok", indices };
}

function firstMatch(rows: Fact[]): number {
  for (let index = 0; index < rows.length; index += 1) {
    if (boolFact(rows[index], "match")) return index;
  }
  return -1;
}

function judgeTransition(params: Fact): Verdict {
  if (!spaceGate(params)) return { action: "raise_space" };
  const expect = intFact(params, "expect_code");
  const target = intFact(params, "target_code");
  if (expect < 0 || expect >= STATUS_NAMES.length
      || target < 0 || target >= STATUS_NAMES.length) {
    return fail(
      "bad_facts", "support draft transition code out of range");
  }
  const rows = rowsFact(params);
  const index = firstMatch(rows);
  if (index < 0) return { action: "raise_missing" };
  if (intFact(rows[index], "status_code") !== expect) {
    return { action: "raise_status", index };
  }
  return {
    action: "transition",
    index,
    target_status: STATUS_NAMES[target],
    apply_edit: boolFact(params, "edit_present"),
    edit_len: TEXT_LIMIT,
  };
}

function judgeSendGate(params: Fact): Verdict {
  // Old order: a missing sender refuses before
  // the Space gate.
  if (!boolFact(params, "sender_present")) {
    return { action: "raise_no_sender" };
  }
  if (!spaceGate(params)) return { action: "raise_space" };
  return { action: "ok" };
}

function judgeSendRow(params: Fact): Verdict {
  const rows = rowsFact(params);
  const index = firstMatch(rows);
  if (index < 0) return { action: "raise_missing" };
  if (intFact(rows[index], "status_code") !== STATUS_APPROVED) {
    return { action: "raise_not_approved", index };
  }
  return { action: "send", index };
}

function judge(method: string, params: Fact): Verdict {
  if (method !== "support_draft") {
    return fail(
      "unknown_method",
      `unknown support draft method: ${method}`);
  }
  switch (params.phase) {
    case "space": return judgeSpace(params);
    case "create_gate": return judgeCreateGate(params);
    case "create_final": return judgeCreateFinal(params);
    case "load": return judgeLoad(params);
    case "list": return judgeList(params);
    case "transition": return judgeTransition(params);
    case "send_gate": return judgeSendGate(params);
    case "send_row": return judgeSendRow(params);
    default:
      return fail(
        "unknown_phase",
        `unknown support draft phase: ${String(params.phase)}`);
  }
}

export interface SupportDraftRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchSupportDraft(
  request: SupportDraftRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.support_draft_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SupportDraftRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSupportDraft(request),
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
