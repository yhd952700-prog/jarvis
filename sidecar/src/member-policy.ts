// Space member-management authorization judgement core: who may add a
// member, change a member's role, remove a member, or delete the
// company, judged over a role snapshot the Python layer supplies.
//
// Upstream provenance: form ported from Rakazo (Apache-2.0, commit
// 1cf4ae3349e602973d8212eb30edb941a26698b3)
// packages/core/src/account/organizations.ts
// (canManageOrganizationMembers: "The owner and admins invite
// people, change their roles and remove them";
// canDeleteOrganization: owner-side delete gate).
// Directory-level licence: packages/core/package.json declares
// "license": "Apache-2.0", covered by the repository root LICENSE
// and NOTICE; no enterprise/ee/AGPL/BSL/SSPL code exists in these
// paths. See sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/company_space/member_policy.py,
// the P1 two-surface convergence, stricter side wins):
// - Upstream canManageOrganizationMembers is role !== "member"
//   (upstream roles are owner/admin/member). JARVIS also has a
//   read-only "viewer" role, so the manager set is exactly
//   owner/admin; viewer/member/unknown roles never manage.
// - Granting "owner", changing or removing an existing owner, and
//   deleting the company are owner-only (upstream delete also
//   requires sole membership and another manageable organization;
//   JARVIS keeps those guards in the store layer -- last-owner and
//   company-has-bots -- and judges only the actor role here).
// - A new member principal may not use the reserved "role:" prefix
//   (Casbin namespace collision; case-insensitive, surrounding
//   whitespace stripped). Existing members with such a name may
//   still be re-roled/removed for cleanup. The same prefix rule
//   stays in Python src/common/principal_names.py for the
//   account-creation/store seams; the literal is pinned equal by
//   tests on both sides (contract mirror, MAX-domains precedent).
// - Target existence is judged by the caller under its own
//   visibility rules and passed in as a fact; this core never
//   leaks existence itself (the legacy surface maps every refusal
//   to a neutral 404).
// - A policy refusal is a verdict ({allowed:false,status,code,
//   message}), not an error. Contract failures (missing/mismatched
//   Space, malformed params, unknown op) throw. When this core is
//   unavailable the Python adapter fails closed with a 503
//   MemberPolicyError and never fabricates an allow.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts) and a payload
//   claiming a Space must claim the envelope Space. Unlike
//   budget/account-email there is no global_legacy bucket: member
//   authorization without a real Space is refused.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const MEMBER_MANAGER_ROLES = ["owner", "admin"] as const;
export const RESERVED_ROLE_PREFIX = "role:";

export class MemberPolicyCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "MemberPolicyCoreError";
    this.reason = reason;
  }
}

export interface MemberPolicyVerdict {
  allowed: boolean;
  status: number;
  code: string;
  message: string;
}

const ALLOW: MemberPolicyVerdict = {
  allowed: true,
  status: 200,
  code: "ok",
  message: "",
};

function refuse(
  status: number,
  code: string,
  message: string,
): MemberPolicyVerdict {
  return { allowed: false, status, code, message };
}

/** Upstream canManageOrganizationMembers, JARVIS role set. */
export function canManageOrganizationMembers(actorRole: string): boolean {
  return (MEMBER_MANAGER_ROLES as readonly string[]).includes(actorRole);
}

export function isReservedRolePrincipal(principal: unknown): boolean {
  const value = typeof principal === "string"
    ? principal
    : String(principal ?? "");
  return value.trim().toLowerCase().startsWith(RESERVED_ROLE_PREFIX);
}

export function validateMemberGrant(params: {
  actor_role: string;
  target_principal: string;
  target_role: string;
  target_exists: boolean;
  existing_role?: string | null;
}): MemberPolicyVerdict {
  const target = String(params.target_principal ?? "").trim();
  const existingRole = params.existing_role ?? null;
  // Reserved names are refused only for new members; a legacy
  // same-named member may still be re-roled/removed for cleanup.
  if (!target || (existingRole === null && isReservedRolePrincipal(target))) {
    return refuse(
      422,
      "reserved_principal",
      "账号名无效：role: 前缀为系统保留，不能作为成员账号。",
    );
  }
  if (!canManageOrganizationMembers(params.actor_role)) {
    return refuse(
      403,
      "space_admin_required",
      "只有 Space 的 owner/admin 能管理成员。",
    );
  }
  if (!params.target_exists) {
    return refuse(404, "principal_not_found", "找不到该账号。");
  }
  if (params.target_role === "owner" && params.actor_role !== "owner") {
    return refuse(
      403,
      "owner_grant_requires_owner",
      "只有 owner 能授予 owner 角色。",
    );
  }
  if (existingRole === "owner" && params.actor_role !== "owner") {
    return refuse(
      403,
      "owner_member_requires_owner",
      "只有 owner 能修改 owner 成员的角色。",
    );
  }
  return ALLOW;
}

export function validateMemberRemoval(params: {
  actor_role: string;
  target_principal: string;
  existing_role?: string | null;
}): MemberPolicyVerdict {
  if (!canManageOrganizationMembers(params.actor_role)) {
    return refuse(
      403,
      "space_admin_required",
      "只有 Space 的 owner/admin 能管理成员。",
    );
  }
  if ((params.existing_role ?? null) === "owner" &&
      params.actor_role !== "owner") {
    return refuse(
      403,
      "owner_member_requires_owner",
      "只有 owner 能移除 owner 成员。",
    );
  }
  return ALLOW;
}

/** Upstream canDeleteOrganization form; JARVIS actor rule only. */
export function validateCompanyDelete(params: {
  actor_role: string;
}): MemberPolicyVerdict {
  if (params.actor_role !== "owner") {
    return refuse(
      403,
      "company_delete_requires_owner",
      "只有 owner 能删除公司。",
    );
  }
  return ALLOW;
}

// ---------------------------------------------------------------------------
// JSON dispatch (Space guard layer)
// ---------------------------------------------------------------------------

export interface MemberPolicyRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unclaimed: envelope Space carries the call
  if (space !== envelopeSpace) {
    throw new MemberPolicyCoreError(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

function stringParam(
  params: Record<string, unknown>,
  key: string,
): string {
  const value = params[key];
  if (typeof value !== "string") {
    throw new MemberPolicyCoreError(
      "invalid_params",
      `${key} must be a string`,
    );
  }
  return value;
}

function optionalRoleParam(
  params: Record<string, unknown>,
  key: string,
): string | null {
  const value = params[key];
  if (value === undefined || value === null) return null;
  if (typeof value !== "string") {
    throw new MemberPolicyCoreError(
      "invalid_params",
      `${key} must be a string or null`,
    );
  }
  return value;
}

export function dispatchMemberPolicy(
  request: MemberPolicyRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) {
    throw new MemberPolicyCoreError("space_missing", "space_id is required");
  }
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  switch (request.method) {
    case "validate_member_grant": {
      if (typeof params.target_exists !== "boolean") {
        throw new MemberPolicyCoreError(
          "invalid_params",
          "target_exists must be a boolean",
        );
      }
      return {
        ...validateMemberGrant({
          actor_role: stringParam(params, "actor_role"),
          target_principal: stringParam(params, "target_principal"),
          target_role: stringParam(params, "target_role"),
          target_exists: params.target_exists,
          existing_role: optionalRoleParam(params, "existing_role"),
        }),
      };
    }
    case "validate_member_removal":
      return {
        ...validateMemberRemoval({
          actor_role: stringParam(params, "actor_role"),
          target_principal: stringParam(params, "target_principal"),
          existing_role: optionalRoleParam(params, "existing_role"),
        }),
      };
    case "validate_company_delete":
      return {
        ...validateCompanyDelete({
          actor_role: stringParam(params, "actor_role"),
        }),
      };
    default:
      throw new MemberPolicyCoreError(
        "unknown_method",
        `unknown member policy method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports dispatchMemberPolicy
// instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MemberPolicyRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchMemberPolicy(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
