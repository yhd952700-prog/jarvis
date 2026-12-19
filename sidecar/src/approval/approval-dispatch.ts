// Approval-face dispatch: routes the backend-five3 approval/asks
// method surface into the single top-level sidecar (converged
// 2026-12-19). Decisions live in approval.ts (Space/always-ask dual
// guard), ../security/permission-command.ts (single copy; the
// safety floor is injected here, bound ON) and safety-floor-gate.ts.
// This file only routes and shapes JSON.
import { validateSpaceContext } from "./approval.ts";
import type { SpaceContext } from "./approval.ts";
import { parseDesktopPresence } from "./computer-asks.ts";
import {
  bindSafetyFloor,
  floorBlockForToolCall,
  heldAtSafetyFloor,
  safetyFloorBlock,
  safetyFloorClears,
  safetyFloorOn,
} from "./safety-floor-gate.ts";
import {
  acpAnswersAlone,
  acpCarriesCommand,
  acpPermissionCommand,
  acpSessionOperationKey,
  acpShellRequest,
  answersAlone,
  permissionCommand,
  shellRequest,
} from "../security/permission-command.ts";

// The safety floor is on inside the sidecar: answersAlone must never
// clear a never-list command just because config was not bound. Python
// approval remains the outer gate; this is the second engine.
bindSafetyFloor(() => ({ safetyFloor: { enabled: true } }));

type Params = Record<string, unknown>;

export const APPROVAL_OPS: readonly string[] = [
  "validate", "permissionCommand", "shellRequest", "answersAlone",
  "acpPermissionCommand", "acpCarriesCommand", "acpAnswersAlone",
  "acpShellRequest", "acpSessionOperationKey", "safetyFloor",
  "heldAtSafetyFloor", "floorBlockForToolCall", "parseDesktopPresence",
  "info",
];

/** Dispatch one approval op (payload = backend-five3 params shape). */
export function dispatchApproval(op: string, p: Params): unknown {
  switch (op) {
    case "validate":
      return validateSpaceContext(p as SpaceContext);
    case "permissionCommand":
      return { command: permissionCommand(p.command, p.cwd) ?? null };
    case "shellRequest":
      return shellRequest(p.command, p.cwd);
    case "answersAlone":
      return { answersAlone: answersAlone(p.command, safetyFloorClears) };
    case "acpPermissionCommand":
      return {
        command: acpPermissionCommand(p.rawInput, p.launchCwd as string | undefined) ?? null,
      };
    case "acpCarriesCommand":
      return { carries: acpCarriesCommand(p.rawInput) };
    case "acpAnswersAlone":
      return { answersAlone: acpAnswersAlone(p.rawInput, safetyFloorClears) };
    case "acpShellRequest":
      return acpShellRequest(p.isShellCommand === true, p.rawInput, p.launchCwd as string | undefined);
    case "acpSessionOperationKey":
      return { key: acpSessionOperationKey(p.toolCall) };
    case "safetyFloor":
      return {
        clears: safetyFloorClears(p.command as string | undefined),
        block: safetyFloorBlock(p.command as string | undefined),
      };
    case "heldAtSafetyFloor":
      return heldAtSafetyFloor(p.event as never, p.verdict as never);
    case "floorBlockForToolCall":
      return { block: floorBlockForToolCall(p.call as never) };
    case "parseDesktopPresence":
      return { presence: parseDesktopPresence(p.presence) };
    case "info":
      return { safetyFloorOn: safetyFloorOn() };
    default:
      throw Object.assign(new Error(`unknown approval op: ${op}`), {
        reason: "method_not_found",
      });
  }
}
