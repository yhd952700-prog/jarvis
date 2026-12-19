// Ported from OpenClaw @66c4daa, MIT License:
//  - src/agents/sandbox/tool-policy.ts (classify/isToolAllowed,
//    layered resolve, default-deny filtering for explicit allows)
//  - src/agents/glob-pattern.ts (compile/match, verbatim)
//  - src/agents/tool-policy-shared.ts (normalizeToolPolicyName,
//    expandToolGroups, allowlist intersection, verbatim mechanisms)
//
// This module is the SINGLE tool allow/deny authority for JARVIS
// (dual-engine ruling). The former Python scatter in
// src/dual_engine/gate.py (exact-match tool_policy_decision,
// intersect_tool_allowlists, READ_ONLY_TOOL_NAMES) is deleted; the
// read-only registry below is that list, moved here.
//
// JARVIS adaptations (fail-closed):
//  - Tool names, groups and defaults are JARVIS's own registered set,
//    never OpenClaw's catalogue (DEFAULT_TOOL_ALLOW/DENY and
//    CORE_TOOL_GROUPS are not carried over). Groups and aliases are
//    injected by the caller; the built-in registry is the read-only
//    set only, and no alias widens access by default.
//  - Default is DENY: with no policy configured, only registered
//    read-only tool names are allowed. An unregistered name —
//    including a forged look-alike of a read-only name, or a name
//    whose third-party annotation claims readOnly — is refused.
//    Names, prefixes or annotations alone never grant access; only
//    exact registration does (OpenMausBot agent-tool-policy
//    principle, Apache-2.0 a6a2b8b).
//  - Upstream classify treats an empty allow list as "no allow
//    restriction". JARVIS resolved policies always carry an explicit
//    allow list, and isToolAllowed refuses when that list is empty
//    or does not match. Deny always wins over allow.
function normalizeLowercaseStringOrEmpty(value: unknown): string {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

function uniqueStrings(values: Iterable<string>): string[] {
  return [...new Set(values)];
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// ---- glob-pattern.ts (verbatim) ----
type CompiledGlobPattern =
  | { kind: "all" }
  | { kind: "exact"; value: string }
  | { kind: "regex"; value: RegExp };

function compileGlobPattern(params: {
  raw: string;
  normalize: (value: string) => string;
}): CompiledGlobPattern {
  const normalized = params.normalize(params.raw);
  if (normalized === "*") {
    return { kind: "all" };
  }
  if (!normalized.includes("*")) {
    return { kind: "exact", value: normalized };
  }
  return {
    kind: "regex",
    value: new RegExp(`^${escapeRegExp(normalized).replaceAll("\\*", ".*")}$`),
  };
}

export function compileGlobPatterns(params: {
  raw?: string[] | undefined;
  normalize: (value: string) => string;
}): CompiledGlobPattern[] {
  if (!Array.isArray(params.raw)) {
    return [];
  }
  return params.raw
    .map((raw) => compileGlobPattern({ raw, normalize: params.normalize }))
    .filter((pattern) => pattern.kind !== "exact" || pattern.value);
}

export function matchesAnyGlobPattern(value: string, patterns: CompiledGlobPattern[]): boolean {
  for (const pattern of patterns) {
    if (
      pattern.kind === "all" ||
      (pattern.kind === "exact" && value === pattern.value) ||
      (pattern.kind === "regex" && pattern.value.test(value))
    ) {
      return true;
    }
  }
  return false;
}

// ---- tool-policy-shared.ts mechanisms (groups/aliases injected) ----
export type ToolPolicyRegistry = {
  groups?: Record<string, string[]>;
  aliases?: Record<string, string>;
};

export function normalizeToolPolicyName(name: string, registry?: ToolPolicyRegistry): string {
  const normalized = normalizeLowercaseStringOrEmpty(name);
  return registry?.aliases?.[normalized] ?? normalized;
}

export function normalizeToolList(list?: string[], registry?: ToolPolicyRegistry) {
  if (!list) {
    return [];
  }
  return list.map((name) => normalizeToolPolicyName(name, registry)).filter(Boolean);
}

export function expandToolGroups(list?: string[], registry?: ToolPolicyRegistry) {
  const normalized = normalizeToolList(list, registry);
  const expanded: string[] = [];
  for (const value of normalized) {
    const group =
      registry?.groups && Object.hasOwn(registry.groups, value)
        ? registry.groups[value]
        : undefined;
    if (group) {
      expanded.push(...normalizeToolList(group, registry));
      continue;
    }
    expanded.push(value);
  }
  return uniqueStrings(expanded);
}

const TOOL_ALLOWLIST_INTERSECTION = Symbol.for("jarvis.toolAllowlistIntersection");
type ToolAllowlistWithIntersection = readonly string[] & {
  [TOOL_ALLOWLIST_INTERSECTION]?: readonly string[][];
};

export function attachToolAllowlistIntersection(
  toolsAllow: string[],
  restrictions: readonly string[][],
): string[] {
  Object.defineProperty(toolsAllow, TOOL_ALLOWLIST_INTERSECTION, {
    configurable: true,
    enumerable: false,
    value: restrictions,
  });
  return toolsAllow;
}

export function readToolAllowlistIntersection(
  toolsAllow: readonly string[],
): readonly string[][] | undefined {
  return (toolsAllow as ToolAllowlistWithIntersection)[TOOL_ALLOWLIST_INTERSECTION];
}

/** Delegation can only narrow: layered allowlists intersect. */
export function intersectToolAllowlists(
  ...allowlists: Array<string[] | undefined>
): string[] | undefined {
  let result: Set<string> | undefined;
  for (const list of allowlists) {
    if (list === undefined) {
      continue;
    }
    const normalized = new Set(normalizeToolList(list));
    result =
      result === undefined
        ? normalized
        : new Set([...result].filter((name) => normalized.has(name)));
  }
  return result === undefined ? undefined : [...result].sort();
}

// ---- JARVIS registered read-only tools (moved from gate.py) ----
export const READ_ONLY_TOOL_NAMES: ReadonlySet<string> = new Set([
  "list_bots",
  "list_team_setup",
  "list_models",
  "list_shared_computers",
  "list_rooms",
  "list_threads",
  "assignment_status",
  "session_search",
  "tool_result_read",
  "trigger_info",
  "list_waits",
  "skills_list",
  "list_unread_notifications",
  "usage_limits",
  "what_changed",
  "board_list",
]);

export type ToolPolicy = {
  allow?: string[];
  deny?: string[];
};

export type ResolvedToolPolicy = {
  allow: string[];
  deny: string[];
  sources: { allow: string; deny: string };
};

function pickConfiguredList(
  field: "allow" | "alsoAllow" | "deny",
  agent?: ToolPolicy & { alsoAllow?: string[] },
  global?: ToolPolicy & { alsoAllow?: string[] },
): { values?: string[]; source: string } {
  for (const [source, values] of [
    ["agent", agent?.[field]],
    ["global", global?.[field]],
  ] as const) {
    if (Array.isArray(values)) {
      return { values, source };
    }
  }
  return { values: undefined, source: "default" };
}

function mergeAllowlist(
  base: string[] | undefined,
  extra: string[] | undefined,
  defaultAllow: readonly string[],
): string[] {
  if (base?.length === 0) {
    return [];
  }
  const resolved = base ?? defaultAllow;
  return extra?.length ? uniqueStrings([...resolved, ...extra]) : [...resolved];
}

function filterDefaultDenyForExplicitAllows(params: {
  deny: string[];
  explicitAllowPatterns: string[];
  registry?: ToolPolicyRegistry;
}): string[] {
  if (params.explicitAllowPatterns.length === 0) {
    return [...params.deny];
  }
  const allowPatterns = compileGlobPatterns({
    raw: expandToolGroups(params.explicitAllowPatterns, params.registry),
    normalize: (name) => normalizeToolPolicyName(name, params.registry),
  });
  if (allowPatterns.length === 0) {
    return [...params.deny];
  }
  return params.deny.filter(
    (toolName) =>
      !matchesAnyGlobPattern(normalizeToolPolicyName(toolName, params.registry), allowPatterns),
  );
}

/**
 * Resolve agent/global/default layers into one explicit policy.
 * Default allow is exactly the registered read-only set; default
 * deny is empty because default-deny already refuses everything
 * unregistered. Explicit allows can lift a default deny entry
 * (upstream filterDefaultDenyForExplicitAllows), never the reverse.
 */
export function resolveToolPolicy(params?: {
  agent?: ToolPolicy & { alsoAllow?: string[] };
  global?: ToolPolicy & { alsoAllow?: string[] };
  defaultDeny?: string[];
  registry?: ToolPolicyRegistry;
}): ResolvedToolPolicy {
  const allowConfig = pickConfiguredList("allow", params?.agent, params?.global);
  const alsoAllowConfig = pickConfiguredList("alsoAllow", params?.agent, params?.global);
  const denyConfig = pickConfiguredList("deny", params?.agent, params?.global);
  const explicitAllowPatterns = uniqueStrings([
    ...(allowConfig.values ?? []),
    ...(alsoAllowConfig.values ?? []),
  ]);
  const resolvedAllow = mergeAllowlist(
    allowConfig.values,
    alsoAllowConfig.values,
    [...READ_ONLY_TOOL_NAMES],
  );
  const resolvedDeny =
    denyConfig.values !== undefined
      ? [...denyConfig.values]
      : filterDefaultDenyForExplicitAllows({
          deny: params?.defaultDeny ?? [],
          explicitAllowPatterns,
          registry: params?.registry,
        });
  return {
    allow: expandToolGroups(resolvedAllow, params?.registry),
    deny: expandToolGroups(resolvedDeny, params?.registry),
    sources: {
      allow: allowConfig.values !== undefined ? allowConfig.source : alsoAllowConfig.source,
      deny: denyConfig.source,
    },
  };
}

export function classifyToolAgainstToolPolicy(
  name: string,
  policy: ToolPolicy,
  registry?: ToolPolicyRegistry,
) {
  const normalized = normalizeToolPolicyName(name, registry);
  const normalize = (value: string) => normalizeToolPolicyName(value, registry);
  const deny = compileGlobPatterns({
    raw: expandToolGroups(policy.deny ?? [], registry),
    normalize,
  });
  const blockedByDeny = matchesAnyGlobPattern(normalized, deny);
  const allow = compileGlobPatterns({
    raw: expandToolGroups(policy.allow ?? [], registry),
    normalize,
  });
  // JARVIS default-deny seam: an empty allow list allows nothing
  // (upstream treated it as unrestricted; resolved JARVIS policies
  // always carry an explicit allow list).
  const blockedByAllow =
    !blockedByDeny && (allow.length === 0 || !matchesAnyGlobPattern(normalized, allow));
  return { blockedByDeny, blockedByAllow };
}

export function isToolAllowed(
  policy: ToolPolicy,
  name: string,
  registry?: ToolPolicyRegistry,
): boolean {
  const { blockedByDeny, blockedByAllow } = classifyToolAgainstToolPolicy(name, policy, registry);
  return !blockedByDeny && !blockedByAllow;
}

/**
 * Decide one tool call. `annotations` (e.g. a third party claiming
 * readOnly) are accepted in the request shape and deliberately
 * ignored: they never grant access.
 */
export function decideToolCall(params: {
  tool: string;
  agent?: ToolPolicy & { alsoAllow?: string[] };
  global?: ToolPolicy & { alsoAllow?: string[] };
  defaultDeny?: string[];
  registry?: ToolPolicyRegistry;
  annotations?: Record<string, unknown>;
}): { allowed: boolean; reason: string; policy: ResolvedToolPolicy } {
  const policy = resolveToolPolicy(params);
  const { blockedByDeny, blockedByAllow } = classifyToolAgainstToolPolicy(
    params.tool,
    policy,
    params.registry,
  );
  if (blockedByDeny) {
    return { allowed: false, reason: "denied_by_deny_list", policy };
  }
  if (blockedByAllow) {
    return { allowed: false, reason: "not_in_allow_list", policy };
  }
  return { allowed: true, reason: "allowed", policy };
}
