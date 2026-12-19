"""Sandbox validation: the single pure-algorithm policy layer shared
by plugins/sandbox and Computer sandboxes (execution backends stay
separately registered; only validation is unified).

Provenance / adoption
---------------------
Pure algorithms rewritten in Python (no upstream code copied) from
OpenClaw @ 66c4daa, MIT -- see src/integrations/openclaw/{LICENSE.txt,
THIRD_PARTY_NOTICES.md,SBOM-openclaw.json}:

* src/agents/sandbox/bind-spec.ts -- splitSandboxBindSpec, including
  the Windows drive-letter separator rule.
* src/agents/sandbox/validate-sandbox-security.ts -- blocked host
  paths (/etc, /proc, /sys, /dev, /root, /boot, /run, docker.sock),
  blocked home subpaths (.aws/.config/.docker/.gnupg/.netrc/.npm/
  .ssh/.cargo), reserved container targets, unconfined
  seccomp/apparmor rejection, non-absolute and outside-allowed-roots
  bind rejection, covers/targets distinction.
* src/agents/sandbox/mount-plan.ts + mount-plan.prepare.ts -- the
  mount plan is prepared and validated before any backend runs;
  duplicate/overlapping targets are rejected here, not at runtime.
* src/agents/sandbox/sanitize-env-vars.ts -- secret-shaped env names
  blocked, strict allowlist mode, NUL / >32KiB / long-base64
  credential-shaped values rejected.

Jarvis additions: allowed_roots is how a Space workspace confines
binds (only this Space's directory may be mounted); privileged,
dangerous capabilities and device passthrough are rejected outright
(no dangerouslyAllow* escape hatch is carried over).
"""
from __future__ import annotations

import os
import posixpath
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

BLOCKED_HOST_PATHS = (
    "/etc", "/private/etc", "/proc", "/sys", "/dev", "/root", "/boot",
    "/run", "/var/run", "/private/var/run",
    "/var/run/docker.sock", "/private/var/run/docker.sock",
    "/run/docker.sock",
)
BLOCKED_HOME_SUBPATHS = (
    ".aws", ".cargo", ".config", ".docker", ".gnupg", ".netrc",
    ".npm", ".ssh",
)
RESERVED_CONTAINER_TARGETS = ("/workspace", "/agent-workspace")
BLOCKED_PROFILES = frozenset({"unconfined"})
DANGEROUS_CAPABILITIES = frozenset({
    "ALL", "SYS_ADMIN", "SYS_MODULE", "SYS_PTRACE", "SYS_TIME",
    "NET_ADMIN", "DAC_READ_SEARCH", "DAC_OVERRIDE", "MKNOD",
    "SYS_RAWIO", "AUDIT_CONTROL", "MAC_ADMIN", "MAC_OVERRIDE",
})
MAX_ENV_VALUE_BYTES = 32768

_SECRET_NAME_RE = re.compile(
    r"(SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|PRIVATE[_-]?KEY|"
    r"CREDENTIAL|AUTH|SESSION|COOKIE|BEARER)", re.I)
_BLOCKED_ENV_PATTERNS = (
    re.compile(r"^AWS_(SECRET_ACCESS_KEY|SECRET_KEY|SESSION_TOKEN)$", re.I),
    re.compile(r"_ADMIN_KEY$", re.I),
    _SECRET_NAME_RE,
)
_ALLOWED_ENV_PATTERNS = (
    re.compile(r"^LANG$"), re.compile(r"^LC_.*$", re.I),
    re.compile(r"^PATH$", re.I), re.compile(r"^HOME$", re.I),
    re.compile(r"^USER$", re.I), re.compile(r"^SHELL$", re.I),
    re.compile(r"^TERM$", re.I), re.compile(r"^TZ$", re.I),
    re.compile(r"^NODE_ENV$", re.I),
)
_DRIVE_PREFIX = re.compile(r"^[A-Za-z]:[\\/]")
_BASE64_CREDENTIAL = re.compile(r"^[A-Za-z0-9+/=]{80,}$")


class SandboxPolicyError(ValueError):
    """Validation denial with a machine-readable ``reason``."""

    def __init__(self, reason: str, message: str = ""):
        self.reason = reason
        super().__init__(message or reason)


# ------------------------------------------------------------ bind spec
def _bind_separator_index(spec: str) -> int:
    start = 2 if _DRIVE_PREFIX.match(spec) else 0
    return spec.find(":", start)


def split_bind_spec(spec: str, *, allow_windows_container_path: bool = False
                    ) -> Optional[Tuple[str, str, str]]:
    """OpenClaw splitSandboxBindSpec: host:container[:options]."""
    spec = str(spec or "")
    separator = _bind_separator_index(spec)
    if separator == -1:
        return None
    host = spec[:separator]
    rest = spec[separator + 1:]
    options_start = (_bind_separator_index(rest)
                     if allow_windows_container_path else rest.find(":"))
    if options_start == -1:
        return host, rest, ""
    return host, rest[:options_start], rest[options_start + 1:]


@dataclass(frozen=True)
class BindMount:
    host_path: str
    container_path: str
    read_only: bool = True

    def to_spec(self) -> str:
        return (f"{self.host_path}:{self.container_path}"
                + (":ro" if self.read_only else ":rw"))


def _normalize(path: str) -> str:
    text = str(path or "").replace("\\", "/").strip()
    if _DRIVE_PREFIX.match(text):
        drive, rest = text[:2].lower(), text[2:]
        return drive + (posixpath.normpath("/" + rest.lstrip("/"))
                        if rest.strip("/") else "/")
    if not text.startswith("/"):
        return text
    return posixpath.normpath(text)


def _is_absolute(path: str) -> bool:
    return path.startswith("/") or bool(_DRIVE_PREFIX.match(path))


def _inside(child: str, parent: str) -> bool:
    child_n, parent_n = _normalize(child), _normalize(parent)
    return child_n == parent_n or child_n.startswith(parent_n.rstrip("/") + "/")


def _canonical(path: str) -> str:
    """Resolve symlinks through the existing ancestor (OpenClaw
    resolveSandboxHostPathViaExistingAncestor), so a symlink inside
    an allowed root cannot smuggle a blocked target in."""
    normalized = _normalize(path)
    if _DRIVE_PREFIX.match(normalized):
        return normalized
    existing = normalized
    suffix: List[str] = []
    while existing and existing != "/" and not os.path.lexists(existing):
        head, tail = os.path.split(existing)
        if not tail:
            break
        suffix.append(tail)
        existing = head
    if existing and os.path.lexists(existing):
        resolved = os.path.realpath(existing).replace("\\", "/")
        for part in reversed(suffix):
            resolved = resolved.rstrip("/") + "/" + part
        return _normalize(resolved)
    return normalized


def blocked_bind_reason(bind: str, *, home_dir: Optional[str] = None
                        ) -> Optional[str]:
    """None when the bind source is safe, else a reason string."""
    parsed = split_bind_spec(bind, allow_windows_container_path=True)
    source_raw = parsed[0] if parsed else str(bind or "")
    if not _is_absolute(source_raw):
        return f"non_absolute:{source_raw}"
    for candidate in {_normalize(source_raw), _canonical(source_raw)}:
        if candidate == "/":
            return "covers:/"
        blocked = list(BLOCKED_HOST_PATHS)
        home = _normalize(home_dir or os.path.expanduser("~"))
        if home and home != "/":
            blocked += [home + "/" + sub for sub in BLOCKED_HOME_SUBPATHS]
            # The home directory itself covers every blocked subpath.
            if candidate == home:
                return f"covers:{home}"
        for path in blocked:
            if _inside(candidate, path):
                return f"targets:{path}"
            if _inside(path, candidate):
                return f"covers:{path}"
    return None


def plan_mounts(binds: Sequence[str], *,
                allowed_roots: Sequence[str] = (),
                home_dir: Optional[str] = None) -> List[BindMount]:
    """Prepare + validate a mount plan.  Every bind must parse, be
    absolute, avoid blocked paths, stay inside allowed_roots when
    given (the Space confinement), avoid reserved container
    targets, and not collide with another mount target."""
    plan: List[BindMount] = []
    seen_targets: Dict[str, str] = {}
    roots = [_normalize(r) for r in allowed_roots if str(r).strip()]
    for raw in binds or ():
        parsed = split_bind_spec(str(raw), allow_windows_container_path=True)
        if parsed is None:
            raise SandboxPolicyError("bind_unparseable", str(raw))
        host, container, options = parsed
        if not container.startswith("/") and not _DRIVE_PREFIX.match(container):
            raise SandboxPolicyError("container_path_not_absolute", str(raw))
        reason = blocked_bind_reason(str(raw), home_dir=home_dir)
        if reason:
            raise SandboxPolicyError("bind_blocked", f"{raw}: {reason}")
        host_n = _canonical(host)
        if roots and not any(_inside(host_n, root) for root in roots):
            raise SandboxPolicyError(
                "bind_outside_allowed_roots",
                f"{host} is outside the allowed roots {roots}")
        container_n = _normalize(container)
        for reserved in RESERVED_CONTAINER_TARGETS:
            if container_n == reserved:
                raise SandboxPolicyError(
                    "reserved_container_target",
                    f"{container} is reserved for the workspace mount")
        if container_n in seen_targets:
            raise SandboxPolicyError(
                "mount_target_collision",
                f"{container} is mounted twice")
        for other in seen_targets:
            if _inside(container_n, other) or _inside(other, container_n):
                raise SandboxPolicyError(
                    "mount_target_overlap",
                    f"{container} overlaps {other}")
        opts = {o.strip().lower() for o in options.split(",") if o.strip()}
        unknown = opts - {"ro", "rw", "z", "Z", "shared", "slave",
                          "private", "rshared", "rslave", "rprivate",
                          "cached", "delegated", "consistent"}
        if unknown:
            raise SandboxPolicyError("bind_option_unknown",
                                     f"{raw}: {sorted(unknown)}")
        seen_targets[container_n] = host_n
        plan.append(BindMount(host_path=host_n,
                              container_path=container_n,
                              read_only="rw" not in opts))
    return plan


# -------------------------------------------------------------- env vars
@dataclass
class EnvSanitization:
    allowed: Dict[str, str] = field(default_factory=dict)
    blocked: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def validate_env_value(value: str) -> Optional[str]:
    if "\x00" in value:
        return "contains null bytes"
    if len(value.encode("utf-8")) > MAX_ENV_VALUE_BYTES:
        return "value exceeds maximum length"
    if _BASE64_CREDENTIAL.match(value):
        return "value looks like base64-encoded credential data"
    return None


def sanitize_env_vars(env: Mapping[str, Optional[str]], *,
                      strict: bool = False,
                      extra_blocked: Iterable[re.Pattern] = (),
                      extra_allowed: Iterable[re.Pattern] = ()
                      ) -> EnvSanitization:
    """OpenClaw sanitizeEnvVars: secret-shaped names never enter a
    sandbox; strict mode is allowlist-only."""
    blocked_patterns = list(_BLOCKED_ENV_PATTERNS) + list(extra_blocked)
    allowed_patterns = list(_ALLOWED_ENV_PATTERNS) + list(extra_allowed)
    result = EnvSanitization()
    for raw_key, value in (env or {}).items():
        key = str(raw_key or "").strip()
        if not key or value is None:
            continue
        value = str(value)
        if any(p.search(key) for p in blocked_patterns):
            result.blocked.append(key)
            continue
        if strict and not any(p.search(key) for p in allowed_patterns):
            result.blocked.append(key)
            continue
        problem = validate_env_value(value)
        if problem:
            result.blocked.append(key)
            result.warnings.append(f"{key}: {problem}")
            continue
        result.allowed[key] = value
    return result


# -------------------------------------------------------- whole-config
def validate_sandbox_security(config: Mapping[str, object], *,
                              allowed_roots: Sequence[str] = (),
                              home_dir: Optional[str] = None
                              ) -> Dict[str, object]:
    """Validate a sandbox config dict before any backend runs it.

    Recognised keys: binds (list of specs), env (mapping),
    network_mode, privileged, cap_add, devices, seccomp_profile,
    apparmor_profile.  Returns the sanitized plan:
    {mounts: [BindMount], env: {...}, blocked_env: [...]}.
    Raises SandboxPolicyError on the first hard violation.
    """
    cfg = dict(config or {})
    if cfg.get("privileged"):
        raise SandboxPolicyError("privileged_forbidden")
    caps = {str(c).strip().upper() for c in (cfg.get("cap_add") or ())}
    dangerous = caps & DANGEROUS_CAPABILITIES
    if dangerous:
        raise SandboxPolicyError("dangerous_capability",
                                 ",".join(sorted(dangerous)))
    if cfg.get("devices"):
        raise SandboxPolicyError("device_passthrough_forbidden")
    for key in ("seccomp_profile", "apparmor_profile"):
        profile = str(cfg.get(key) or "").strip().lower()
        if profile in BLOCKED_PROFILES:
            raise SandboxPolicyError(f"{key}_unconfined")
    network = str(cfg.get("network_mode") or "").strip().lower()
    if network in ("host",) or network.startswith(("container:", "ns:")):
        raise SandboxPolicyError("network_mode_blocked", network)
    mounts = plan_mounts([str(b) for b in (cfg.get("binds") or ())],
                         allowed_roots=allowed_roots, home_dir=home_dir)
    env = sanitize_env_vars(
        {str(k): (None if v is None else str(v))
         for k, v in dict(cfg.get("env") or {}).items()})
    return {"mounts": mounts, "env": env.allowed,
            "blocked_env": env.blocked, "env_warnings": env.warnings}


__all__ = [
    "BLOCKED_HOME_SUBPATHS", "BLOCKED_HOST_PATHS", "BindMount",
    "DANGEROUS_CAPABILITIES", "EnvSanitization", "MAX_ENV_VALUE_BYTES",
    "RESERVED_CONTAINER_TARGETS", "SandboxPolicyError",
    "blocked_bind_reason", "plan_mounts", "sanitize_env_vars",
    "split_bind_spec", "validate_env_value", "validate_sandbox_security",
]
