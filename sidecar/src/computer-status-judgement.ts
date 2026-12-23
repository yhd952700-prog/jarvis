// Computer status judgement core: the
// deterministic verdicts behind
// src/integrations/rakazo/computer_status.py --
// state normalisation (maintenance -> booting,
// quarantined -> error, suspending -> running,
// known states pass through, unknown ->
// stopped), mode (dedicated only for a present
// computer whose scope is not team, else team),
// takeover visibility (only the person the bot
// asked, or an anonymous viewer, learns a
// takeover is pending), screen availability
// (present, no maintenance, running/booting),
// the status slot order with conditional
// computerId / shared entries, and the
// disk-full warning (percent from used/free,
// shown only at >= 90 and above the dismissed
// percent). The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps the probes staged in the old order
// (work truthiness, kind/state extraction,
// maintenance and state equality probes, scope,
// holder, takeover, screen maintenance,
// dimensions, busy name, capability flags, id,
// shared, then disk figures and only when the
// percent reaches the warning line the
// dismissed percent) and extracts typed facts
// only: truthiness / equality booleans,
// dimension decimal text and float bit
// patterns. Bot/computer/viewer ids, names,
// kind/holder text and every other payload
// value never cross IPC and are refilled
// locally by slot; exception text never
// crosses either. A core outage fails closed:
// no computer verdict is fabricated. Cold path
// only: the desktop-control computer status
// surface.
//
// Upstream provenance: Rakazo (Apache-2.0,
// commit 1cf4ae3349e602973d8212eb30edb941a26698b3)
// apps/api/src/computers/computer-status.ts
// (toComputerStatus; ComputerStatus contract).
// The judgement returns to its upstream
// language; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. No
// enterprise/ee paths.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the computer row is derived by
// the gateway from real desktop-session /
// browser / terminal state; no session means
// state stopped and screenAvailable false
// (honest, no fake screen); controlLeaseId is
// never fabricated (Jarvis has no such lease);
// disk-full percent is omitted unless real
// disk figures are supplied. Quirks preserved:
// maintenance wins over every raw state,
// unknown states read stopped, a missing
// computer still reports mode team / kind
// local / 1280x800, takeoverRequested can be
// the raw equality result object, and the
// dismissed percent is probed only when the
// warning line is reached. Equality /
// truthiness / float conversion of exotic
// objects is probed locally exactly as legacy;
// only the resulting booleans and bit patterns
// cross. Registered narrowing: dimension
// decimal-text extraction probes str(int),
// which legacy did not; an exotic int subclass
// __str__ side effect is not reproduced.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the status surface is
// owner-global and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ComputerStatusCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ComputerStatusCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ComputerStatusCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `computer status fact ${key} is not boolean`);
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
      "bad_facts", `computer status fact ${key} is not boolean`);
  }
  return value;
}

function intTextFact(
  fact: Record<string, unknown>, key: string,
): string {
  const value = fact[key];
  if (typeof value !== "string" || !/^-?\d+$/.test(value)) {
    return fail(
      "bad_facts", `computer status fact ${key} is not int text`);
  }
  return value;
}

function bitsFact(
  fact: Record<string, unknown>, key: string,
): string | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !/^[0-9a-f]{16}$/.test(value)) {
    return fail(
      "bad_facts", `computer status fact ${key} is not float bits`);
  }
  return value;
}

function floatFromBits(bits: string): number {
  const view = new DataView(new ArrayBuffer(8));
  for (let i = 0; i < 8; i += 1) {
    view.setUint8(i, parseInt(bits.slice(i * 2, i * 2 + 2), 16));
  }
  return view.getFloat64(0);
}

function bitsFromFloat(value: number): string {
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  let out = "";
  for (let i = 0; i < 8; i += 1) {
    out += view.getUint8(i).toString(16).padStart(2, "0");
  }
  return out;
}

const KNOWN_STATES = [
  "stopped", "booting", "running", "suspended", "error",
];

function stateVerdict(params: Record<string, unknown>): string {
  const maintenance = nullableBoolFact(params, "maintenance_truthy");
  const quarantined = nullableBoolFact(params, "eq_quarantined");
  const suspending = nullableBoolFact(params, "eq_suspending");
  const knownRaw = params.known_matches;
  if (maintenance === true) {
    if (quarantined !== null || suspending !== null
        || knownRaw !== null && knownRaw !== undefined) {
      return fail("bad_facts", "state probed under maintenance");
    }
    return "booting";
  }
  if (quarantined === null) {
    return fail("bad_facts", "quarantined equality not probed");
  }
  if (quarantined) {
    if (suspending !== null
        || knownRaw !== null && knownRaw !== undefined) {
      return fail("bad_facts", "state probed past quarantined");
    }
    return "error";
  }
  if (suspending === null) {
    return fail("bad_facts", "suspending equality not probed");
  }
  if (suspending) {
    if (knownRaw !== null && knownRaw !== undefined) {
      return fail("bad_facts", "state probed past suspending");
    }
    return "running";
  }
  if (!Array.isArray(knownRaw) || knownRaw.length < 1
      || knownRaw.length > KNOWN_STATES.length) {
    return fail("bad_facts", "known state matches malformed");
  }
  const matches = knownRaw.map((value, index) => {
    if (typeof value !== "boolean") {
      return fail(
        "bad_facts", `known match ${index} is not boolean`);
    }
    return value;
  });
  const hit = matches.indexOf(true);
  if (hit >= 0 && hit !== matches.length - 1) {
    return fail("bad_facts", "known state probed past first match");
  }
  if (hit < 0 && matches.length !== KNOWN_STATES.length) {
    return fail("bad_facts", "known state probing stopped early");
  }
  return hit >= 0 ? KNOWN_STATES[hit] : "stopped";
}

function statusPhase(params: Record<string, unknown>): Verdict {
  const state = stateVerdict(params);
  const modeComputer = boolFact(params, "mode_computer_truthy");
  const scopeNeTeam = nullableBoolFact(params, "scope_ne_team");
  if (modeComputer && scopeNeTeam === null) {
    return fail("bad_facts", "scope not probed for present computer");
  }
  if (!modeComputer && scopeNeTeam !== null) {
    return fail("bad_facts", "scope probed for absent computer");
  }
  const mode = modeComputer && scopeNeTeam ? "dedicated" : "team";

  const takeoverBool = boolFact(params, "takeover_bool");
  const viewerTruthy = nullableBoolFact(params, "viewer_truthy");
  let takeoverKind: string;
  if (!takeoverBool) {
    if (viewerTruthy !== null) {
      return fail("bad_facts", "takeover probed while not requested");
    }
    takeoverKind = "false";
  } else if (viewerTruthy === null) {
    return fail("bad_facts", "viewer not probed while requested");
  } else if (!viewerTruthy) {
    takeoverKind = "true";
  } else {
    takeoverKind = "eq_result";
  }

  const screenComputer = boolFact(params, "screen_computer_bool");
  const screenMaintenance = nullableBoolFact(
    params, "screen_maintenance_truthy");
  if (screenComputer && screenMaintenance === null) {
    return fail("bad_facts", "screen maintenance not probed");
  }
  if (!screenComputer && screenMaintenance !== null) {
    return fail("bad_facts", "screen maintenance probed while absent");
  }
  const screenAvailable = screenComputer && !screenMaintenance
    && (state === "running" || state === "booting");

  const width = intTextFact(params, "screen_width");
  const height = intTextFact(params, "screen_height");
  const canUpdate = boolFact(params, "can_update");
  const terminalAvailable = boolFact(params, "terminal_available");

  const idComputer = boolFact(params, "id_computer_truthy");
  const idTruthy = nullableBoolFact(params, "id_truthy");
  if (idComputer && idTruthy === null) {
    return fail("bad_facts", "computer id not probed");
  }
  if (!idComputer && idTruthy !== null) {
    return fail("bad_facts", "computer id probed while absent");
  }
  const includeComputerId = idComputer && idTruthy === true;
  const includeShared = boolFact(params, "shared_truthy");

  const slots = [
    "botId", "mode", "kind", "state", "controlHolder",
    "controlBotId", "takeoverRequested", "screenAvailable",
    "screenWidth", "screenHeight", "homeRevision", "busyBotName",
    "canUpdate", "terminalAvailable",
  ];
  if (includeComputerId) slots.push("computerId");
  if (includeShared) slots.push("shared");
  return {
    action: "status",
    slots,
    state,
    mode,
    takeover_kind: takeoverKind,
    screen_available: screenAvailable,
    screen_width: width,
    screen_height: height,
    can_update: canUpdate,
    terminal_available: terminalAvailable,
    include_computer_id: includeComputerId,
    include_shared: includeShared,
  };
}

function diskPhase(params: Record<string, unknown>): Verdict {
  const computerTruthy = boolFact(params, "computer_truthy");
  const usedNone = nullableBoolFact(params, "used_none");
  const freeNone = nullableBoolFact(params, "free_none");
  const usedBits = bitsFact(params, "used_bits");
  const freeBits = bitsFact(params, "free_bits");
  const used2Bits = bitsFact(params, "used2_bits");
  if (!computerTruthy) {
    if (usedNone !== null || freeNone !== null || usedBits !== null
        || freeBits !== null || used2Bits !== null) {
      return fail("bad_facts", "disk probed for absent computer");
    }
    return {
      action: "disk", percent_bits: null, needs_dismissed: false,
    };
  }
  if (usedNone === null || freeNone === null) {
    return fail("bad_facts", "disk figures not probed");
  }
  if (usedNone || freeNone) {
    if (usedBits !== null || freeBits !== null || used2Bits !== null) {
      return fail("bad_facts", "disk floats probed while missing");
    }
    return {
      action: "disk", percent_bits: null, needs_dismissed: false,
    };
  }
  if (usedBits === null || freeBits === null) {
    return fail("bad_facts", "disk float bits missing");
  }
  const total = floatFromBits(usedBits) + floatFromBits(freeBits);
  if (!(total > 0)) {
    if (used2Bits !== null) {
      return fail("bad_facts", "used re-probed for non-positive total");
    }
    return {
      action: "disk", percent_bits: null, needs_dismissed: false,
    };
  }
  if (used2Bits === null) {
    return fail("bad_facts", "used not re-probed for positive total");
  }
  const percent = floatFromBits(used2Bits) / total * 100.0;
  return {
    action: "disk",
    percent_bits: bitsFromFloat(percent),
    needs_dismissed: percent >= 90,
  };
}

function diskFinalPhase(params: Record<string, unknown>): Verdict {
  const percentBits = bitsFact(params, "percent_bits");
  const dismissedBits = bitsFact(params, "dismissed_bits");
  if (percentBits === null || dismissedBits === null) {
    return fail("bad_facts", "disk final bits missing");
  }
  const percent = floatFromBits(percentBits);
  if (!(percent >= 90)) {
    return fail("bad_facts", "dismissed probed below warning line");
  }
  return {
    action: "disk_final",
    include: percent > floatFromBits(dismissedBits),
    percent_bits: percentBits,
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "computer_status") {
    return fail(
      "unknown_method",
      `unknown computer status method: ${method}`);
  }
  switch (params.phase) {
    case "status":
      return statusPhase(params);
    case "disk":
      return diskPhase(params);
    case "disk_final":
      return diskFinalPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown computer status phase: ${String(params.phase)}`,
      );
  }
}

export interface ComputerStatusRequest {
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

export function dispatchComputerStatus(
  request: ComputerStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.computer_status_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ComputerStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchComputerStatus(request),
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
