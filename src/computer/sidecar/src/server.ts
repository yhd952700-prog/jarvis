// JARVIS Computer sidecar: Node engine of the dual-engine Computer core
// (Hughes ruling 2026-12-19, "要带双引擎").
//
// Authority split (single truth, no patch overlap):
//   * Persistent state truth: Python ComputerLeaseRegistry (SQLite).
//     This process is stateless -- no database, no second ledger, no
//     lease rows. Every answer is a pure decision over the request.
//   * Transition authority: Rakazo lifecycle/recovery/idle/wake/
//     replacement core ported under src/rakazo/ (Apache-2.0). Python
//     carries no duplicate transition table; it persists verdicts.
//   * Approval face: OpenMausBot computer-asks / permission-command /
//     safety-floor ported under src/openmausbot/ (Apache-2.0,
//     enterprise/ excluded), plus the JARVIS always-ask + Space
//     re-validation layer in src/approval.ts. Both engines guard
//     Space/approval; either refusing means refusal.
//   * Fail-closed: if this process is down, Python refuses desktop
//     actions and lifecycle transitions; it never falls back to a
//     Python copy of the transition logic.
//
// Transport: stdio newline-delimited JSON-RPC 2.0. Chosen over
// localhost HTTP: no listening port to secure, no token to mint/store/
// leak, process lifetime == pipe lifetime, and the Python supervisor
// (src/computer/sidecar_client.py) owns spawn/health/timeout/kill.
// Zero third-party dependencies; Node >= 24 native TypeScript
// type-stripping runs the .ts sources directly (erasable syntax only).
import { createInterface } from "node:readline";

import { validateSpaceContext, type SpaceContext } from "./approval.ts";
import {
  decideIdleSweep, decideTransition, decideWake,
} from "./rakazo/computer-lifecycle.ts";
import {
  damageRecovery, failedProvision, failedReplacementState,
  needsWorkspaceRestore, provisionRollback,
} from "./rakazo/computer-recovery.ts";
import {
  EXECUTION_LEASE_MS, hasForeignExecutionLease,
  isAbandonedLifecycleClaim, isLiveSuspending, screenLeaseIdForRun,
} from "./rakazo/computer-execution-lease.ts";
import {
  computerIdleSleepEnabled, computerMaxActiveMs, mayNeedSleep,
  routineSleepNotAfter, sandboxIdleMs,
  unbilledComputerMaxActiveMs,
} from "./rakazo/computer-idle.ts";
import { parseDesktopPresence } from "./openmausbot/computer-asks.ts";
import {
  acpAnswersAlone, acpCarriesCommand, acpPermissionCommand,
  acpSessionOperationKey, acpShellRequest, answersAlone,
  permissionCommand, shellRequest,
} from "./openmausbot/permission-command.ts";
import {
  bindSafetyFloor, floorBlockForToolCall, heldAtSafetyFloor,
  safetyFloorBlock, safetyFloorClears, safetyFloorOn,
} from "./openmausbot/safety-floor-gate.ts";

// The safety floor is on inside the sidecar: answersAlone must never
// clear a never-list command just because config was not bound. Python
// approval remains the outer gate; this is the second engine.
bindSafetyFloor(() => ({ safetyFloor: { enabled: true } }));

type Params = Record<string, unknown>;

function dateOrNull(value: unknown): Date | null {
  return typeof value === "number" && Number.isFinite(value) ? new Date(value) : null;
}

function guard(params: Params): void {
  const verdict = validateSpaceContext(params as SpaceContext);
  if (!verdict.allowed) {
    throw Object.assign(new Error(verdict.reason), { reason: verdict.reason });
  }
}

const METHODS: Record<string, (params: Params) => unknown> = {
  "sidecar.health": () => ({
    ok: true,
    engine: "node",
    node: process.version,
    executionLeaseMs: EXECUTION_LEASE_MS,
    safetyFloorOn: safetyFloorOn(),
  }),

  // -- Rakazo lifecycle / recovery / idle / wake decisions ----------
  "computer.transition": (p) => { guard(p); return decideTransition(p.from, p.to); },
  "computer.wake": (p) => { guard(p); return decideWake(p.from); },
  "computer.idleSweep": (p) => ({
    computerIds: decideIdleSweep(
      (p.computers as Array<{ computerId: string; state: string; lastActivityAtMs: number }>) ?? [],
      Number(p.idleMs ?? sandboxIdleMs()),
      Number(p.nowMs ?? Date.now()),
    ),
  }),
  "computer.damageRecovery": (p) => ({
    action: damageRecovery(
      {
        homeRevisionAt: dateOrNull(p.homeRevisionAtMs),
        autoRecoveredAt: dateOrNull(p.autoRecoveredAtMs),
      },
      { id: String(p.computerId ?? ""), kind: String(p.kind ?? ""),
        providerRef: (p.providerRef as string | null) ?? null,
        fresh: p.fresh === true },
    ),
  }),
  "computer.provisionRollback": (p) => ({
    ref: provisionRollback(
      (p.ref as never) ?? undefined, p.reconnecting === true, p.damaged === true) ?? null,
  }),
  "computer.failedProvision": (p) =>
    failedProvision(p.existing as never, p.input as never),
  "computer.needsWorkspaceRestore": (p) => ({
    restore: needsWorkspaceRestore(p.existing as never, p.ref as never, p.reclaimed === true),
  }),
  "computer.failedReplacementState": (p) => ({
    state: failedReplacementState(
      String(p.previous ?? ""), p.phase as never, p.retained === true) ?? null,
  }),
  "computer.isAbandonedClaim": (p) => ({
    abandoned: isAbandonedLifecycleClaim(
      dateOrNull(p.updatedAtMs), Number(p.nowMs ?? Date.now())),
  }),
  "computer.isLiveSuspending": (p) => ({
    live: isLiveSuspending({
      state: String(p.state ?? ""), updatedAt: dateOrNull(p.updatedAtMs) }),
  }),
  "computer.hasForeignLease": (p) => ({
    foreign: hasForeignExecutionLease(
      (p.leases as never) ?? [], String(p.computerId ?? ""),
      String(p.botId ?? ""), Number(p.nowMs ?? Date.now())),
  }),
  "computer.screenLeaseId": (p) => ({
    screenLeaseId: screenLeaseIdForRun(
      (p.lease as never) ?? null, String(p.runId ?? ""), Number(p.fence ?? 0)),
  }),
  "computer.idlePolicy": () => ({
    sandboxIdleMs: sandboxIdleMs(),
    computerMaxActiveMs: computerMaxActiveMs(),
    unbilledComputerMaxActiveMs: unbilledComputerMaxActiveMs(),
    idleSleepEnabled: computerIdleSleepEnabled(),
    routineSleepNotAfterMs: routineSleepNotAfter().getTime(),
  }),
  "computer.mayNeedSleep": (p) => ({
    mayNeedSleep: mayNeedSleep({
      state: String(p.state ?? ""),
      updatedAt: dateOrNull(p.updatedAtMs) ?? new Date(0) }),
  }),
  // -- OpenMausBot approval face -------------------------------------
  "approval.validate": (p) => validateSpaceContext(p as SpaceContext),
  "approval.permissionCommand": (p) => ({
    command: permissionCommand(p.command, p.cwd) ?? null,
  }),
  "approval.shellRequest": (p) => shellRequest(p.command, p.cwd),
  "approval.answersAlone": (p) => ({ answersAlone: answersAlone(p.command) }),
  "approval.acpPermissionCommand": (p) => ({
    command: acpPermissionCommand(p.rawInput, p.launchCwd as string | undefined) ?? null,
  }),
  "approval.acpCarriesCommand": (p) => ({ carries: acpCarriesCommand(p.rawInput) }),
  "approval.acpAnswersAlone": (p) => ({ answersAlone: acpAnswersAlone(p.rawInput) }),
  "approval.acpShellRequest": (p) =>
    acpShellRequest(p.isShellCommand === true, p.rawInput, p.launchCwd as string | undefined),
  "approval.acpSessionOperationKey": (p) => ({
    key: acpSessionOperationKey(p.toolCall),
  }),
  "approval.safetyFloor": (p) => ({
    clears: safetyFloorClears(p.command as string | undefined),
    block: safetyFloorBlock(p.command as string | undefined),
  }),
  "approval.heldAtSafetyFloor": (p) =>
    heldAtSafetyFloor(p.event as never, p.verdict as never),
  "approval.floorBlockForToolCall": (p) => ({
    block: floorBlockForToolCall(p.call as never),
  }),
  "asks.parseDesktopPresence": (p) => ({
    presence: parseDesktopPresence(p.presence),
  }),
};

export function handleRequest(request: unknown): Record<string, unknown> {
  const req = (request ?? {}) as { id?: unknown; method?: unknown; params?: unknown };
  const id = req.id ?? null;
  const method = typeof req.method === "string" ? req.method : "";
  const fn = METHODS[method];
  if (!fn) {
    return { jsonrpc: "2.0", id, error: { code: -32601, message: "method_not_found", data: { reason: "method_not_found" } } };
  }
  try {
    const result = fn((req.params ?? {}) as Params);
    return { jsonrpc: "2.0", id, result };
  } catch (error) {
    const reason = (error as { reason?: string }).reason ?? "sidecar_error";
    return {
      jsonrpc: "2.0", id,
      error: { code: -32000, message: reason, data: { reason } },
    };
  }
}

if (process.argv[1] && import.meta.url.endsWith(process.argv[1].split("/").pop() ?? "")) {
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed: unknown;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(JSON.stringify({
        jsonrpc: "2.0", id: null,
        error: { code: -32700, message: "parse_error", data: { reason: "parse_error" } },
      }) + "\n");
      return;
    }
    process.stdout.write(JSON.stringify(handleRequest(parsed)) + "\n");
  });
}
