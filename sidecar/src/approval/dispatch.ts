// Approval-face dispatch for the single sidecar (backend five-fusion
// batch 4 convergence): the OpenMausBot computer-asks / safety-floor
// core and the JARVIS Space/always-ask re-validation that previously
// lived in the second (stdio) sidecar under src/computer/sidecar now
// run here, behind the one HMAC IPC contract. permission-command is
// NOT duplicated here: sidecar/src/security/permission-command.ts is
// the single copy.
import { validateSpaceContext, type SpaceContext } from "./approval.ts";
import { parseDesktopPresence } from "./computer-asks.ts";
import {
  bindSafetyFloor,
  floorBlockForToolCall,
  heldAtSafetyFloor,
  safetyFloorBlock,
  safetyFloorClears,
} from "./safety-floor-gate.ts";

// Safety floor is on inside the sidecar: a never-list command must not
// clear just because config was not bound. Python approval is the
// outer gate; this is the second engine.
bindSafetyFloor(() => ({ safetyFloor: { enabled: true } }));

export function dispatchApproval(request: {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}): unknown {
  const params = request.params ?? {};
  switch (request.method) {
    case "validate": {
      // Envelope space (signed, checked by server) must be the context
      // space; a payload claiming another Space is cross-Space refusal.
      const ctx = params as SpaceContext;
      if (typeof ctx.spaceId === "string" && ctx.spaceId.trim()
          && ctx.spaceId.trim() !== request.space_id) {
        return { allowed: false, reason: "cross_space" };
      }
      return validateSpaceContext({ ...ctx, spaceId: request.space_id });
    }
    case "safety_floor":
      return {
        clears: safetyFloorClears(params.command as string | undefined),
        block: safetyFloorBlock(params.command as string | undefined),
      };
    case "held_at_safety_floor":
      return heldAtSafetyFloor(params.event as never, params.verdict as never);
    case "floor_block_for_tool_call":
      return { block: floorBlockForToolCall(params.call as never) };
    case "parse_desktop_presence":
      return { presence: parseDesktopPresence(params.presence) };
    default:
      throw new Error(`unknown approval method: ${request.method}`);
  }
}
