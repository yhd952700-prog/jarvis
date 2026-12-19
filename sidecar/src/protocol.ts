// Typed IPC contract for the JARVIS dual-engine Node sidecar.
//
// This is the TypeScript half of the single IPC contract; the Python
// half lives in src/dual_engine/protocol.py and must mirror the
// constants, schemas and error codes defined here. Zero third-party
// dependencies: only node:crypto. Types are erasable so Node >= 24 can
// run this file directly without a build step.
//
// Upstream provenance: adapted broker form only -- deny-by-default
// method allowlist after OpenMausBot Permission Broker (Apache-2.0,
// server/agent-tool-policy.ts, server/drivers/permission-command.ts)
// and OpenClaw tool policy (MIT, src/agents/cli-runner/tool-policy.ts).
// Neither upstream signs IPC between runtimes, so the HMAC/nonce/
// loopback fence is the JARVIS seam; no upstream code is copied and
// OpenMausBot enterprise/ was not consulted. space_id is reserved for
// the later Space layer: signed, but not trusted for authorization
// until that layer and its negative tests land.

import { createHash, createHmac, timingSafeEqual } from "node:crypto";

export const PROTOCOL_VERSION = 1;
export const SIDECAR_VERSION = "1.0.0";
export const MIN_NODE_MAJOR = 24;
// Mirror of src/dual_engine/protocol.py: runtime tolerance floor is
// >=24.16.0 <25; the bundled Node pin is 24.24.0 (Rakazo ^24.24),
// see packaging/dual-engine-manifest.json. A dev machine below the
// pin (local v24.22.1) still runs, the gap is registered, not hidden.
export const MIN_NODE_VERSION: readonly [number, number, number] = [24, 16, 0];
export const MAX_NODE_VERSION_EXCLUSIVE: readonly [number, number, number] = [25, 0, 0];
export const PINNED_NODE_VERSION: readonly [number, number, number] = [24, 24, 0];
export const RPC_PATH = "/rpc";
export const MAX_BODY_BYTES = 1024 * 1024;
export const TIMESTAMP_WINDOW_MS = 30_000;
export const SIGNATURE_HEADER = "x-jarvis-signature";
const SIGNATURE_PREFIX = "v1=";

export type ErrorCode =
  | "CONTRACT_INVALID"
  | "CONTRACT_VERSION_MISMATCH"
  | "METHOD_UNKNOWN"
  | "AUTH_SIGNATURE_INVALID"
  | "AUTH_TIMESTAMP_SKEW"
  | "AUTH_REPLAY"
  | "AUTH_TOKEN_MISSING"
  | "NETWORK_NON_LOOPBACK"
  | "REQUEST_TOO_LARGE"
  | "REQUEST_TIMEOUT"
  | "REQUEST_CANCELLED"
  | "SIDECAR_UNAVAILABLE"
  | "SIDECAR_STARTUP_FAILED"
  | "NODE_VERSION_UNSUPPORTED"
  | "INTERNAL";

export class RpcError extends Error {
  code: ErrorCode;
  status: number;
  retryable: boolean;

  constructor(
    code: ErrorCode,
    message: string,
    status: number,
    retryable: boolean = false,
  ) {
    super(message);
    this.code = code;
    this.status = status;
    this.retryable = retryable;
  }
}

// ---------------------------------------------------------------------------
// JSON schemas (mirrored in src/dual_engine/protocol.py)
// ---------------------------------------------------------------------------

export interface Schema {
  type?: string;
  const?: unknown;
  enum?: unknown[];
  required?: string[];
  properties?: Record<string, Schema>;
  additionalProperties?: boolean;
  items?: Schema;
  minItems?: number;
  maxItems?: number;
  minLength?: number;
  maxLength?: number;
  pattern?: string;
  minimum?: number;
  maximum?: number;
}

const EMPTY_PARAMS: Schema = {
  type: "object",
  properties: {},
  additionalProperties: false,
};

export const METHOD_SCHEMAS: Record<
  string,
  { params: Schema; result: Schema }
> = {
  handshake: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: [
        "protocol",
        "sidecar_version",
        "node_version",
        "pid",
        "methods",
        "stateless",
        "uptime_ms",
      ],
      properties: {
        protocol: { const: PROTOCOL_VERSION },
        sidecar_version: { type: "string", pattern: "^\\d+\\.\\d+\\.\\d+$" },
        node_version: { type: "string", pattern: "^v\\d+\\.\\d+\\.\\d+$" },
        pid: { type: "integer", minimum: 1 },
        methods: {
          type: "array",
          items: { type: "string", minLength: 1 },
          minItems: 1,
        },
        stateless: { const: true },
        uptime_ms: { type: "integer", minimum: 0 },
      },
      additionalProperties: false,
    },
  },
  health: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: ["status", "uptime_ms", "in_flight", "rss_bytes"],
      properties: {
        status: { enum: ["ok"] },
        uptime_ms: { type: "integer", minimum: 0 },
        in_flight: { type: "integer", minimum: 0 },
        rss_bytes: { type: "integer", minimum: 0 },
      },
      additionalProperties: false,
    },
  },
  "probe.echo": {
    params: {
      type: "object",
      required: ["message"],
      properties: {
        message: { type: "string", maxLength: 4096 },
        delay_ms: { type: "integer", minimum: 0, maximum: 10_000 },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["message", "delay_ms"],
      properties: {
        message: { type: "string", maxLength: 4096 },
        delay_ms: { type: "integer", minimum: 0, maximum: 10_000 },
      },
      additionalProperties: false,
    },
  },
  "computer.recovery": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "computer.lease": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "computer.idle": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "approval.validate": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "security.sandbox_validate": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "security.tool_policy": {
    params: {
      type: "object",
      required: ["space_id", "op", "payload"],
      properties: {
        space_id: { type: "string", minLength: 1, maxLength: 128 },
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "system.idle_sweep": {
    // System op: no Space of its own (sweeps every Space's idle leases;
    // decision in computer-lease.ts lease_idle_sweep). Signed envelope
    // carries no space_id; params must not claim one either.
    params: {
      type: "object",
      required: ["payload"],
      properties: {
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  "system.lease_pure": {
    // Pure lease helpers (damage/abandoned) with no Space; op whitelist
    // enforced in server dispatch.
    params: {
      type: "object",
      required: ["op", "payload"],
      properties: {
        op: { type: "string", minLength: 1, maxLength: 64 },
        payload: { type: "object" },
      },
      additionalProperties: false,
    },
    result: {
      type: "object",
      required: ["outcome"],
      properties: { outcome: { type: "object" } },
      additionalProperties: false,
    },
  },
  shutdown: {
    params: EMPTY_PARAMS,
    result: {
      type: "object",
      required: ["status"],
      properties: { status: { enum: ["shutting_down"] } },
      additionalProperties: false,
    },
  },
};

export const REQUEST_ENVELOPE_SCHEMA: Schema = {
  type: "object",
  required: ["protocol", "id", "method", "params", "timestamp_ms", "nonce"],
  properties: {
    protocol: { const: PROTOCOL_VERSION },
    id: { type: "string", minLength: 1, maxLength: 128 },
    method: { type: "string", minLength: 1, maxLength: 128 },
    params: { type: "object" },
    timestamp_ms: { type: "integer", minimum: 0 },
    nonce: { type: "string", minLength: 16, maxLength: 128 },
    space_id: { type: "string", minLength: 1, maxLength: 128 },
  },
  additionalProperties: false,
};

function typeMatches(expected: string, value: unknown): boolean {
  switch (expected) {
    case "object":
      return typeof value === "object" && value !== null && !Array.isArray(value);
    case "array":
      return Array.isArray(value);
    case "string":
      return typeof value === "string";
    case "boolean":
      return typeof value === "boolean";
    case "integer":
      return typeof value === "number" && Number.isInteger(value);
    case "number":
      return typeof value === "number" && Number.isFinite(value);
    case "null":
      return value === null;
    default:
      return false;
  }
}

export function validate(schema: Schema, value: unknown, path: string = "$"): void {
  const fail = (reason: string): never => {
    throw new RpcError("CONTRACT_INVALID", `${path}: ${reason}`, 400);
  };
  if (schema.const !== undefined && value !== schema.const) {
    fail(`must equal ${JSON.stringify(schema.const)}`);
  }
  if (schema.enum !== undefined && !schema.enum.includes(value)) {
    fail(`must be one of ${JSON.stringify(schema.enum)}`);
  }
  if (schema.type !== undefined && !typeMatches(schema.type, value)) {
    fail(`must be of type ${schema.type}`);
  }
  if (typeMatches("object", value)) {
    const obj = value as Record<string, unknown>;
    for (const key of schema.required ?? []) {
      if (!(key in obj)) fail(`missing required field '${key}'`);
    }
    const properties = schema.properties ?? {};
    if (schema.additionalProperties === false) {
      for (const key of Object.keys(obj)) {
        if (!(key in properties)) fail(`unknown field '${key}'`);
      }
    }
    for (const [key, subschema] of Object.entries(properties)) {
      if (key in obj) validate(subschema, obj[key], `${path}.${key}`);
    }
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      fail("too few items");
    }
    if (schema.maxItems !== undefined && value.length > schema.maxItems) {
      fail("too many items");
    }
    if (schema.items !== undefined) {
      value.forEach((item, index) =>
        validate(schema.items as Schema, item, `${path}[${index}]`),
      );
    }
  }
  if (typeof value === "string") {
    if (schema.minLength !== undefined && value.length < schema.minLength) {
      fail("string too short");
    }
    if (schema.maxLength !== undefined && value.length > schema.maxLength) {
      fail("string too long");
    }
    if (schema.pattern !== undefined && !new RegExp(schema.pattern).test(value)) {
      fail("string does not match required pattern");
    }
  }
  if (typeof value === "number") {
    if (schema.minimum !== undefined && value < schema.minimum) {
      fail("number below minimum");
    }
    if (schema.maximum !== undefined && value > schema.maximum) {
      fail("number above maximum");
    }
  }
}

// ---------------------------------------------------------------------------
// Signing
// ---------------------------------------------------------------------------

function hmacHex(token: string, message: string): string {
  return createHmac("sha256", token).update(message, "utf8").digest("hex");
}

function bodyDigest(body: Buffer): string {
  return createHash("sha256").update(body).digest("hex");
}

export function verifyRequestSignature(
  token: string,
  body: Buffer,
  timestampMs: number,
  nonce: string,
  headerValue: string | undefined,
): boolean {
  if (!headerValue) return false;
  const message = `POST\n${RPC_PATH}\n${timestampMs}\n${nonce}\n${bodyDigest(body)}`;
  const expected = Buffer.from(SIGNATURE_PREFIX + hmacHex(token, message), "utf8");
  const actual = Buffer.from(headerValue.trim(), "utf8");
  return expected.length === actual.length && timingSafeEqual(expected, actual);
}

export function signResponse(
  token: string,
  requestId: string,
  body: Buffer,
): string {
  const message = `RESPONSE\n${requestId}\n${bodyDigest(body)}`;
  return SIGNATURE_PREFIX + hmacHex(token, message);
}

// ---------------------------------------------------------------------------
// Environment fences
// ---------------------------------------------------------------------------

export function isLoopbackAddress(address: string | undefined): boolean {
  if (!address) return false;
  const normalized = address.startsWith("::ffff:")
    ? address.slice("::ffff:".length)
    : address;
  return normalized === "::1" || /^127\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(normalized);
}

export function nodeMajor(version: string): number {
  const match = /^v(\d+)\.\d+\.\d+$/.exec(version.trim());
  return match ? Number(match[1]) : 0;
}

export function parseNodeVersion(
  version: string,
): [number, number, number] | null {
  const match = /^v(\d+)\.(\d+)\.(\d+)$/.exec(version.trim());
  return match
    ? [Number(match[1]), Number(match[2]), Number(match[3])]
    : null;
}

export function isSupportedNodeVersion(version: string): boolean {
  const parsed = parseNodeVersion(version);
  if (!parsed) return false;
  const cmp = (a: readonly number[], b: readonly number[]): number =>
    a[0] - b[0] || a[1] - b[1] || a[2] - b[2];
  return (
    cmp(parsed, MIN_NODE_VERSION) >= 0 &&
    cmp(parsed, MAX_NODE_VERSION_EXCLUSIVE) < 0
  );
}
