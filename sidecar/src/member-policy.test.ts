// Member policy core tests. Manager/delete form follows upstream
// Rakazo organizations.test.ts canManage/canDelete cases (Apache-2.0
// @1cf4ae3349e602973d8212eb30edb941a26698b3); the refusal matrix is
// the JARVIS P1 two-surface convergence carried over from the
// deleted Python judgement, plus the Space guard seam.
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  canManageOrganizationMembers,
  dispatchMemberPolicy,
  isReservedRolePrincipal,
  MEMBER_MANAGER_ROLES,
  MemberPolicyCoreError,
  RESERVED_ROLE_PREFIX,
  validateCompanyDelete,
  validateMemberGrant,
  validateMemberRemoval,
} from "./member-policy.ts";

test("canManageOrganizationMembers: owner/admin only, viewer never", () => {
  assert.deepEqual([...MEMBER_MANAGER_ROLES], ["owner", "admin"]);
  assert.equal(canManageOrganizationMembers("owner"), true);
  assert.equal(canManageOrganizationMembers("admin"), true);
  assert.equal(canManageOrganizationMembers("member"), false);
  assert.equal(canManageOrganizationMembers("viewer"), false);
  assert.equal(canManageOrganizationMembers(""), false);
  assert.equal(canManageOrganizationMembers("root"), false);
});

test("isReservedRolePrincipal pins the role: prefix contract", () => {
  assert.equal(RESERVED_ROLE_PREFIX, "role:");
  assert.equal(isReservedRolePrincipal("role:admin"), true);
  assert.equal(isReservedRolePrincipal(" Role:Owner "), true);
  assert.equal(isReservedRolePrincipal("alice"), false);
  assert.equal(isReservedRolePrincipal("myrole:admin"), false);
  assert.equal(isReservedRolePrincipal(""), false);
});

test("validateMemberGrant allows the converged happy paths", () => {
  const grant = (actor: string, target: string, role: string, extra = {}) =>
    validateMemberGrant({
      actor_role: actor,
      target_principal: target,
      target_role: role,
      target_exists: true,
      ...extra,
    });
  assert.equal(grant("owner", "alice", "owner").allowed, true);
  assert.equal(grant("admin", "alice", "member").allowed, true);
  assert.equal(grant("admin", "alice", "admin").allowed, true);
  assert.equal(grant("admin", "alice", "viewer").allowed, true);
  // Legacy reserved-name member may still be re-roled for cleanup.
  assert.equal(
    grant("owner", "role:admin", "viewer", { existing_role: "member" })
      .allowed,
    true,
  );
});

test("validateMemberGrant refusal matrix keeps status/code order", () => {
  const grant = (params: Parameters<typeof validateMemberGrant>[0]) =>
    validateMemberGrant(params);
  // Reserved/empty target is judged before the actor role.
  let verdict = grant({
    actor_role: "member",
    target_principal: "role:admin",
    target_role: "viewer",
    target_exists: true,
  });
  assert.deepEqual(
    [verdict.allowed, verdict.status, verdict.code],
    [false, 422, "reserved_principal"],
  );
  verdict = grant({
    actor_role: "owner",
    target_principal: "  ",
    target_role: "member",
    target_exists: true,
  });
  assert.equal(verdict.code, "reserved_principal");
  verdict = grant({
    actor_role: "member",
    target_principal: "alice",
    target_role: "member",
    target_exists: true,
  });
  assert.deepEqual(
    [verdict.status, verdict.code],
    [403, "space_admin_required"],
  );
  verdict = grant({
    actor_role: "viewer",
    target_principal: "alice",
    target_role: "member",
    target_exists: true,
  });
  assert.equal(verdict.code, "space_admin_required");
  verdict = grant({
    actor_role: "owner",
    target_principal: "ghost",
    target_role: "member",
    target_exists: false,
  });
  assert.deepEqual(
    [verdict.status, verdict.code],
    [404, "principal_not_found"],
  );
  verdict = grant({
    actor_role: "admin",
    target_principal: "alice",
    target_role: "owner",
    target_exists: true,
  });
  assert.deepEqual(
    [verdict.status, verdict.code],
    [403, "owner_grant_requires_owner"],
  );
  verdict = grant({
    actor_role: "admin",
    target_principal: "boss",
    target_role: "member",
    target_exists: true,
    existing_role: "owner",
  });
  assert.deepEqual(
    [verdict.status, verdict.code],
    [403, "owner_member_requires_owner"],
  );
  assert.equal(
    grant({
      actor_role: "owner",
      target_principal: "boss",
      target_role: "member",
      target_exists: true,
      existing_role: "owner",
    }).allowed,
    true,
  );
});

test("validateMemberRemoval and validateCompanyDelete matrices", () => {
  assert.equal(
    validateMemberRemoval({
      actor_role: "admin",
      target_principal: "alice",
      existing_role: "member",
    }).allowed,
    true,
  );
  let verdict = validateMemberRemoval({
    actor_role: "admin",
    target_principal: "boss",
    existing_role: "owner",
  });
  assert.deepEqual(
    [verdict.status, verdict.code],
    [403, "owner_member_requires_owner"],
  );
  assert.equal(
    validateMemberRemoval({
      actor_role: "owner",
      target_principal: "boss",
      existing_role: "owner",
    }).allowed,
    true,
  );
  verdict = validateMemberRemoval({
    actor_role: "member",
    target_principal: "alice",
    existing_role: "member",
  });
  assert.equal(verdict.code, "space_admin_required");
  assert.equal(validateCompanyDelete({ actor_role: "owner" }).allowed, true);
  verdict = validateCompanyDelete({ actor_role: "admin" });
  assert.deepEqual(
    [verdict.allowed, verdict.status, verdict.code],
    [false, 403, "company_delete_requires_owner"],
  );
  assert.equal(
    validateCompanyDelete({ actor_role: "member" }).allowed,
    false,
  );
});

test("dispatchMemberPolicy Space guard: missing/mismatched refused", () => {
  const grant = {
    actor_role: "owner",
    target_principal: "alice",
    target_role: "member",
    target_exists: true,
  };
  assert.throws(
    () => dispatchMemberPolicy({ method: "validate_member_grant", params: grant }),
    (error: unknown) =>
      error instanceof MemberPolicyCoreError &&
      error.reason === "space_missing",
  );
  assert.throws(
    () =>
      dispatchMemberPolicy({
        space_id: "space-a",
        method: "validate_member_grant",
        params: { ...grant, space_id: "space-b" },
      }),
    (error: unknown) =>
      error instanceof MemberPolicyCoreError &&
      error.reason === "space_mismatch",
  );
  const verdict = dispatchMemberPolicy({
    space_id: "space-a",
    method: "validate_member_grant",
    params: { ...grant, space_id: "space-a" },
  });
  assert.equal(verdict.allowed, true);
});

test("dispatchMemberPolicy refuses malformed params and unknown ops", () => {
  assert.throws(
    () =>
      dispatchMemberPolicy({
        space_id: "space-a",
        method: "validate_member_grant",
        params: { actor_role: "owner" },
      }),
    (error: unknown) =>
      error instanceof MemberPolicyCoreError &&
      error.reason === "invalid_params",
  );
  assert.throws(
    () =>
      dispatchMemberPolicy({
        space_id: "space-a",
        method: "validate_member_grant",
        params: {
          actor_role: "owner",
          target_principal: "alice",
          target_role: "member",
          target_exists: "yes",
        },
      }),
    (error: unknown) =>
      error instanceof MemberPolicyCoreError &&
      error.reason === "invalid_params",
  );
  assert.throws(
    () =>
      dispatchMemberPolicy({
        space_id: "space-a",
        method: "nope",
        params: {},
      }),
    (error: unknown) =>
      error instanceof MemberPolicyCoreError &&
      error.reason === "unknown_method",
  );
});
