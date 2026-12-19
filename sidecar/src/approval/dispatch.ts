// Approval-validate dispatch for the single sidecar (backend
// five-fusion batch 4 convergence): envelope-space adapter over the
// converged approval face (approval-dispatch.ts, shard E). Routing
// and decisions live there / in approval.ts / safety-floor-gate.ts;
// this file only enforces that the signed envelope Space is the
// context Space before delegating, so there is one approval router.
import type { SpaceContext } from "./approval.ts";
import { dispatchApproval as dispatchApprovalFace } from "./approval-dispatch.ts";

const SNAKE_TO_FACE: Record<string, string> = {
  safety_floor: "safetyFloor",
  held_at_safety_floor: "heldAtSafetyFloor",
  floor_block_for_tool_call: "floorBlockForToolCall",
  parse_desktop_presence: "parseDesktopPresence",
};

export function dispatchApproval(request: {
  space_id: string;
  method: string;
  params?: Record<string, unknown>;
}): unknown {
  const params = request.params ?? {};
  if (request.method === "validate") {
    // Envelope space (signed, checked by server) must be the context
    // space; a payload claiming another Space is cross-Space refusal.
    const ctx = params as SpaceContext;
    if (typeof ctx.spaceId === "string" && ctx.spaceId.trim()
        && ctx.spaceId.trim() !== request.space_id) {
      return { allowed: false, reason: "cross_space" };
    }
    return dispatchApprovalFace("validate", { ...ctx, spaceId: request.space_id });
  }
  const faceOp = SNAKE_TO_FACE[request.method];
  if (faceOp) return dispatchApprovalFace(faceOp, params);
  throw new Error(`unknown approval method: ${request.method}`);
}
