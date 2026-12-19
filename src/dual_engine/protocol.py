"""Typed IPC contract for the JARVIS dual-engine Node sidecar.

This module is the Python half of the single IPC contract; the TypeScript
half lives in ``sidecar/src/protocol.ts`` and must mirror the constants,
schemas and error codes defined here.  The contract is deliberately small
and strict:

* every request/response is a JSON envelope with no unknown fields;
* method parameters and results are validated against JSON schemas on
  both sides (unknown fields are rejected, never ignored);
* requests are HMAC-SHA256 signed with a per-process random token and
  carry a timestamp plus nonce inside a bounded acceptance window, so a
  captured request cannot be replayed;
* responses are signed too, so the supervisor can tell the real sidecar
  from any other local process that happens to answer on the port;
* the sidecar is stateless with respect to business truth: it writes no
  files and keeps no ledger.  Python remains the single authority.

Upstream provenance (dual-engine security registration, 2026-12-19):
the five upstreams have no equivalent of this transport-auth seam --
OpenMausBot's Permission Broker (Apache-2.0,
``server/agent-tool-policy.ts`` + ``server/drivers/permission-command.ts``)
and OpenClaw's tool policy (MIT, ``src/agents/cli-runner/tool-policy.ts``)
govern *tool* permission decisions inside one process, not signed IPC
between two runtimes.  What is adapted from them is the broker form:
deny-by-default method allowlist (``METHOD_SCHEMAS`` is the allowlist;
unknown methods and unknown fields are refused, never passed through).
No upstream code is copied here, so no NOTICE obligation arises from
this module; OpenMausBot ``enterprise/`` was not consulted.  The HMAC /
nonce / loopback fence is the JARVIS-specific seam, guarded by the
negative tests in ``tests/test_dual_engine_sidecar.py``.  ``space_id``
is a reserved envelope field for the later Space layer: it is signed
like the rest of the envelope but MUST NOT be trusted for any
authorization decision until that layer lands and its negative tests
pass.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import re
import secrets
import time
import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

PROTOCOL_VERSION = 1
SIDECAR_VERSION = "1.0.0"
MIN_NODE_MAJOR = 24
#: 开发/现装运行时容忍下限（OpenClaw >=24.16<25 取严于 Paperclip）；
#: 随包 Node 钉版更高（24.24.0，Rakazo ^24.24），见
#: packaging/dual-engine-manifest.json。本机 v24.22.1 低于钉版但
#: 高于此下限，sidecar 可跑、差距如实登记，不假称已升钉版。
MIN_NODE_VERSION = (24, 16, 0)
MAX_NODE_VERSION_EXCLUSIVE = (25, 0, 0)
PINNED_NODE_VERSION = (24, 24, 0)
RPC_PATH = "/rpc"
MAX_BODY_BYTES = 1024 * 1024
TIMESTAMP_WINDOW_MS = 30_000
SIGNATURE_HEADER = "x-jarvis-signature"
SIGNATURE_PREFIX = "v1="


class ErrorCode(StrEnum):
    CONTRACT_INVALID = "CONTRACT_INVALID"
    CONTRACT_VERSION_MISMATCH = "CONTRACT_VERSION_MISMATCH"
    METHOD_UNKNOWN = "METHOD_UNKNOWN"
    AUTH_SIGNATURE_INVALID = "AUTH_SIGNATURE_INVALID"
    AUTH_TIMESTAMP_SKEW = "AUTH_TIMESTAMP_SKEW"
    AUTH_REPLAY = "AUTH_REPLAY"
    AUTH_TOKEN_MISSING = "AUTH_TOKEN_MISSING"
    NETWORK_NON_LOOPBACK = "NETWORK_NON_LOOPBACK"
    REQUEST_TOO_LARGE = "REQUEST_TOO_LARGE"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    REQUEST_CANCELLED = "REQUEST_CANCELLED"
    SIDECAR_UNAVAILABLE = "SIDECAR_UNAVAILABLE"
    SIDECAR_STARTUP_FAILED = "SIDECAR_STARTUP_FAILED"
    NODE_VERSION_UNSUPPORTED = "NODE_VERSION_UNSUPPORTED"
    INTERNAL = "INTERNAL"


class SidecarError(Exception):
    """Typed error crossing (or describing) the sidecar boundary."""

    def __init__(
        self,
        code: ErrorCode | str,
        message: str,
        *,
        retryable: bool = False,
        status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = ErrorCode(code)
        self.message = message
        self.retryable = retryable
        self.status = status

    def __repr__(self) -> str:  # never includes secrets by construction
        return (
            f"SidecarError(code={self.code.value!r}, "
            f"message={self.message!r}, retryable={self.retryable!r}, "
            f"status={self.status!r})"
        )


# --------------------------------------------------------------------------
# JSON schemas (mirrored in sidecar/src/protocol.ts)
# --------------------------------------------------------------------------

_EMPTY_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {},
    "additionalProperties": False,
}

METHOD_SCHEMAS: dict[str, dict[str, Any]] = {
    "handshake": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": [
                "protocol",
                "sidecar_version",
                "node_version",
                "pid",
                "methods",
                "stateless",
                "uptime_ms",
            ],
            "properties": {
                "protocol": {"const": PROTOCOL_VERSION},
                "sidecar_version": {
                    "type": "string",
                    "pattern": r"^\d+\.\d+\.\d+$",
                },
                "node_version": {
                    "type": "string",
                    "pattern": r"^v\d+\.\d+\.\d+$",
                },
                "pid": {"type": "integer", "minimum": 1},
                "methods": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1},
                    "minItems": 1,
                },
                "stateless": {"const": True},
                "uptime_ms": {"type": "integer", "minimum": 0},
            },
            "additionalProperties": False,
        },
    },
    "health": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": ["status", "uptime_ms", "in_flight", "rss_bytes"],
            "properties": {
                "status": {"enum": ["ok"]},
                "uptime_ms": {"type": "integer", "minimum": 0},
                "in_flight": {"type": "integer", "minimum": 0},
                "rss_bytes": {"type": "integer", "minimum": 0},
            },
            "additionalProperties": False,
        },
    },
    "probe.echo": {
        "params": {
            "type": "object",
            "required": ["message"],
            "properties": {
                "message": {"type": "string", "maxLength": 4096},
                "delay_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10_000,
                },
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["message", "delay_ms"],
            "properties": {
                "message": {"type": "string", "maxLength": 4096},
                "delay_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10_000,
                },
            },
            "additionalProperties": False,
        },
    },
    "computer.recovery": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "computer.lease": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "computer.idle": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "approval.validate": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "security.sandbox_validate": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "security.tool_policy": {
        "params": {
            "type": "object",
            "required": ["space_id", "op", "payload"],
            "properties": {
                "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "system.idle_sweep": {
        # System op: no Space of its own; see sidecar/src/protocol.ts.
        "params": {
            "type": "object",
            "required": ["payload"],
            "properties": {"payload": {"type": "object"}},
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "system.lease_pure": {
        "params": {
            "type": "object",
            "required": ["op", "payload"],
            "properties": {
                "op": {"type": "string", "minLength": 1, "maxLength": 64},
                "payload": {"type": "object"},
            },
            "additionalProperties": False,
        },
        "result": {
            "type": "object",
            "required": ["outcome"],
            "properties": {"outcome": {"type": "object"}},
            "additionalProperties": False,
        },
    },
    "shutdown": {
        "params": _EMPTY_PARAMS,
        "result": {
            "type": "object",
            "required": ["status"],
            "properties": {"status": {"enum": ["shutting_down"]}},
            "additionalProperties": False,
        },
    },
}

REQUEST_ENVELOPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["protocol", "id", "method", "params", "timestamp_ms", "nonce"],
    "properties": {
        "protocol": {"const": PROTOCOL_VERSION},
        "id": {"type": "string", "minLength": 1, "maxLength": 128},
        "method": {"type": "string", "minLength": 1, "maxLength": 128},
        "params": {"type": "object"},
        "timestamp_ms": {"type": "integer", "minimum": 0},
        "nonce": {"type": "string", "minLength": 16, "maxLength": 128},
        # Space layer: signed; Space-scoped ops require envelope==params
        # space. system.idle_sweep carries none.
        "space_id": {"type": "string", "minLength": 1, "maxLength": 128},
    },
    "additionalProperties": False,
}

_ERROR_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["code", "message", "retryable"],
    "properties": {
        "code": {"type": "string", "pattern": r"^[A-Z][A-Z_]*$"},
        "message": {"type": "string", "maxLength": 512},
        "retryable": {"type": "boolean"},
    },
    "additionalProperties": False,
}


def _type_matches(expected: str, value: Any) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def validate(schema: dict[str, Any], value: Any, path: str = "$") -> None:
    """Validate ``value`` against the supported JSON-schema subset.

    Raises :class:`SidecarError` with ``CONTRACT_INVALID`` on the first
    violation.  Unknown object fields are rejected whenever the schema
    sets ``additionalProperties: false``.
    """

    def fail(reason: str) -> None:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, f"{path}: {reason}"
        )

    if "const" in schema and value != schema["const"]:
        fail(f"must equal {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        fail(f"must be one of {schema['enum']!r}")
    expected = schema.get("type")
    if expected is not None:
        types = expected if isinstance(expected, list) else [expected]
        if not any(_type_matches(t, value) for t in types):
            fail(f"must be of type {expected!r}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                fail(f"missing required field {key!r}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    fail(f"unknown field {key!r}")
        for key, subschema in properties.items():
            if key in value:
                validate(subschema, value[key], f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            fail("too few items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            fail("too many items")
        if "items" in schema:
            for index, item in enumerate(value):
                validate(schema["items"], item, f"{path}[{index}]")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            fail("string too short")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            fail("string too long")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            fail("string does not match required pattern")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            fail("number below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            fail("number above maximum")


def method_schema(method: str) -> dict[str, Any]:
    try:
        return METHOD_SCHEMAS[method]
    except KeyError:
        raise SidecarError(
            ErrorCode.METHOD_UNKNOWN, f"unknown method {method!r}"
        ) from None


# --------------------------------------------------------------------------
# Signing
# --------------------------------------------------------------------------


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _hmac_hex(token: str, message: bytes) -> str:
    return hmac.new(token.encode("utf-8"), message, hashlib.sha256).hexdigest()


def sign_request(token: str, body: bytes, timestamp_ms: int, nonce: str) -> str:
    digest = hashlib.sha256(body).hexdigest()
    message = f"POST\n{RPC_PATH}\n{timestamp_ms}\n{nonce}\n{digest}".encode()
    return SIGNATURE_PREFIX + _hmac_hex(token, message)


def sign_response(token: str, request_id: str, body: bytes) -> str:
    digest = hashlib.sha256(body).hexdigest()
    message = f"RESPONSE\n{request_id}\n{digest}".encode()
    return SIGNATURE_PREFIX + _hmac_hex(token, message)


def verify_response_signature(
    token: str, request_id: str, body: bytes, header_value: str | None
) -> bool:
    if not header_value:
        return False
    expected = sign_response(token, request_id, body)
    return hmac.compare_digest(expected, header_value.strip())


@dataclass(frozen=True)
class SignedRequest:
    request_id: str
    body: bytes
    headers: dict[str, str]


def build_request(
    method: str,
    params: dict[str, Any] | None,
    token: str,
    *,
    request_id: str | None = None,
    timestamp_ms: int | None = None,
    nonce: str | None = None,
    space_id: str | None = None,
) -> SignedRequest:
    """Build and sign one RPC request, validating params first."""
    schema = method_schema(method)
    params = {} if params is None else params
    validate(schema["params"], params, "$.params")
    request_id = request_id or uuid.uuid4().hex
    timestamp_ms = (
        int(time.time() * 1000) if timestamp_ms is None else timestamp_ms
    )
    nonce = nonce or secrets.token_hex(16)
    envelope = {
        "protocol": PROTOCOL_VERSION,
        "id": request_id,
        "method": method,
        "params": params,
        "timestamp_ms": timestamp_ms,
        "nonce": nonce,
    }
    if space_id is not None:
        envelope["space_id"] = space_id
    validate(REQUEST_ENVELOPE_SCHEMA, envelope)
    body = canonical_json(envelope)
    if len(body) > MAX_BODY_BYTES:
        raise SidecarError(
            ErrorCode.REQUEST_TOO_LARGE, "request body exceeds limit"
        )
    headers = {
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
        SIGNATURE_HEADER: sign_request(token, body, timestamp_ms, nonce),
    }
    return SignedRequest(request_id=request_id, body=body, headers=headers)


def parse_response(
    body: bytes,
    *,
    expected_id: str,
    token: str,
    signature_header: str | None,
    status: int,
    method: str,
) -> dict[str, Any]:
    """Verify signature + envelope, return the validated result object."""
    if not verify_response_signature(token, expected_id, body, signature_header):
        raise SidecarError(
            ErrorCode.AUTH_SIGNATURE_INVALID,
            "sidecar response signature verification failed",
            status=status,
        )
    try:
        envelope = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response is not valid JSON",
            status=status,
        ) from None
    if not isinstance(envelope, dict):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response is not an object",
            status=status,
        )
    keys = set(envelope)
    if keys not in (
        {"protocol", "id", "ok", "result"},
        {"protocol", "id", "ok", "error"},
    ):
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID,
            "sidecar response envelope has unknown or missing fields",
            status=status,
        )
    if envelope["protocol"] != PROTOCOL_VERSION:
        raise SidecarError(
            ErrorCode.CONTRACT_VERSION_MISMATCH,
            "sidecar protocol version mismatch",
            status=status,
        )
    if envelope["id"] != expected_id:
        raise SidecarError(
            ErrorCode.CONTRACT_INVALID, "sidecar response id mismatch",
            status=status,
        )
    if envelope["ok"] is True and "result" in envelope:
        result = envelope["result"]
        validate(method_schema(method)["result"], result, "$.result")
        return result
    if envelope["ok"] is False and "error" in envelope:
        validate(_ERROR_SCHEMA, envelope["error"], "$.error")
        error = envelope["error"]
        try:
            code = ErrorCode(error["code"])
        except ValueError:
            code = ErrorCode.INTERNAL
        raise SidecarError(
            code,
            error["message"],
            retryable=bool(error["retryable"]),
            status=status,
        )
    raise SidecarError(
        ErrorCode.CONTRACT_INVALID, "sidecar response ok/result mismatch",
        status=status,
    )


# --------------------------------------------------------------------------
# Environment fences
# --------------------------------------------------------------------------


def is_loopback_host(host: str) -> bool:
    """True only for literal loopback IPs (no DNS names, by design)."""
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


_NODE_VERSION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def parse_node_version(text: str) -> tuple[int, int, int]:
    match = _NODE_VERSION_RE.match(text.strip())
    if not match:
        raise SidecarError(
            ErrorCode.NODE_VERSION_UNSUPPORTED,
            f"cannot parse Node version {text.strip()!r}",
        )
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def require_supported_node(text: str) -> tuple[int, int, int]:
    version = parse_node_version(text)
    if not (MIN_NODE_VERSION <= version < MAX_NODE_VERSION_EXCLUSIVE):
        raise SidecarError(
            ErrorCode.NODE_VERSION_UNSUPPORTED,
            "Node >=24.16.0,<25 required (bundled pin 24.24.0), found v"
            f"{version[0]}.{version[1]}.{version[2]}",
        )
    return version
