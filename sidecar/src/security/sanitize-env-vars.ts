// Ported from OpenClaw src/agents/sandbox/sanitize-env-vars.ts
// (+ SECRET_ENV_NAME_RE from src/secrets/secret-env-name.ts).
// Upstream commit 66c4daa, MIT License.
// JARVIS adaptation (documented, no behaviour weakening):
//  - Upstream reads a plugin-metadata snapshot to build the known-secret
//    name set and a gateway-credential registry. JARVIS has neither
//    registry in the sidecar yet, so both sets are injected by the caller
//    (options.knownSecretNames / options.gatewayCredentialNames). Empty
//    injection still blocks by name pattern; it never allows more than
//    upstream would with empty registries.
//  - resolveDockerEnvPolicyEpoch (config-hash epoch) is not ported: it is
//    OpenClaw config-migration machinery, not a security predicate.
export const SECRET_ENV_NAME_RE = /_?(API_KEY|TOKEN|PASSWORD|PRIVATE_KEY|SECRET)$/i;

const BLOCKED_ENV_VAR_PATTERNS: ReadonlyArray<RegExp> = [
  /^AWS_(SECRET_ACCESS_KEY|SECRET_KEY|SESSION_TOKEN)$/i,
  /_ADMIN_KEY$/i,
  SECRET_ENV_NAME_RE,
];

const ALLOWED_ENV_VAR_PATTERNS: ReadonlyArray<RegExp> = [
  /^LANG$/,
  /^LC_.*$/i,
  /^PATH$/i,
  /^HOME$/i,
  /^USER$/i,
  /^SHELL$/i,
  /^TERM$/i,
  /^TZ$/i,
  /^NODE_ENV$/i,
];

export type EnvVarSanitizationResult = {
  allowed: Record<string, string>;
  blocked: string[];
  warnings: string[];
};

export type EnvSanitizationOptions = {
  strictMode?: boolean;
  customBlockedPatterns?: ReadonlyArray<RegExp>;
  customAllowedPatterns?: ReadonlyArray<RegExp>;
  knownSecretNames?: Iterable<string>;
  gatewayCredentialNames?: Iterable<string>;
};

const MAX_ENV_VAR_VALUE_BYTES = 32768;

export function validateEnvVarValue(value: string): string | undefined {
  if (value.includes("\0")) {
    return "Contains null bytes";
  }
  if (Buffer.byteLength(value, "utf8") > MAX_ENV_VAR_VALUE_BYTES) {
    return "Value exceeds maximum length";
  }
  if (/^[A-Za-z0-9+/=]{80,}$/.test(value)) {
    return "Value looks like base64-encoded credential data";
  }
  return undefined;
}

function matchesAnyPattern(value: string, patterns: readonly RegExp[]): boolean {
  return patterns.some((pattern) => pattern.test(value));
}

function upperSet(names: Iterable<string> | undefined): ReadonlySet<string> {
  const out = new Set<string>();
  for (const name of names ?? []) {
    const trimmed = name.trim();
    if (trimmed) out.add(trimmed.toUpperCase());
  }
  return out;
}

export function sanitizeEnvVars(
  envVars: Record<string, string | undefined>,
  options: EnvSanitizationOptions = {},
): EnvVarSanitizationResult {
  const blockedPatterns = [...BLOCKED_ENV_VAR_PATTERNS, ...(options.customBlockedPatterns ?? [])];
  const allowedPatterns = [...ALLOWED_ENV_VAR_PATTERNS, ...(options.customAllowedPatterns ?? [])];
  const knownSecretNames = upperSet(options.knownSecretNames);
  const gatewayCredentialNames = upperSet(options.gatewayCredentialNames);

  return sanitizeSandboxEnvValues(
    envVars,
    (key) =>
      gatewayCredentialNames.has(key.toUpperCase()) ||
      knownSecretNames.has(key.toUpperCase()) ||
      matchesAnyPattern(key, blockedPatterns) ||
      (Boolean(options.strictMode) && !matchesAnyPattern(key, allowedPatterns)),
  );
}

export function sanitizeExplicitSandboxEnvVars(
  envVars: Record<string, string | undefined>,
): EnvVarSanitizationResult {
  return sanitizeSandboxEnvValues(envVars);
}

function sanitizeSandboxEnvValues(
  envVars: Record<string, string | undefined>,
  isBlockedName?: (key: string) => boolean,
): EnvVarSanitizationResult {
  const allowed: Record<string, string> = {};
  const blocked: string[] = [];
  const warnings: string[] = [];

  for (const [rawKey, value] of Object.entries(envVars)) {
    const key = rawKey.trim();
    if (!key || value === undefined) {
      continue;
    }

    if (isBlockedName?.(key)) {
      blocked.push(key);
      continue;
    }

    const warning = validateEnvVarValue(value);
    if (warning) {
      if (warning === "Contains null bytes") {
        blocked.push(key);
        continue;
      }
      warnings.push(`${key}: ${warning}`);
    }

    allowed[key] = value;
  }

  return { allowed, blocked, warnings };
}
