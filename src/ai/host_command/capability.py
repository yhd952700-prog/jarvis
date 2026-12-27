"""U1 — host-command capability model (default-empty => deny-all).

A :class:`HostCommandCapability` describes a *grant*: a scoped permission to run a
class of host commands. The catalog starts **empty**, so with no grants the
policy engine denies everything. Flipping the global enablement gate ON does not
grant anything -- capabilities must be registered explicitly. This is the
default-DENY guarantee at the capability layer.

Structured matching (anti-induction §1)
----------------------------------------
Grants are matched **structurally** -- program + subcommand + per-position
argument shapes -- never by whole-string glob. The old ``command_glob``
(``fnmatch("git *")``) let one entry bless ``git`` followed by *any*
arguments, including dangerous ones, so it is retired: registering a
capability that only sets ``command_glob`` raises :class:`ValueError`
unless the catalog was explicitly built with ``allow_legacy_glob=True``
(migration escape hatch; the broker never enables it).

Matching rules (all must hold):

* ``adapter`` / ``require_shell`` filters as before;
* ``use_shell=True`` requires the entry to set ``allow_shell=True``;
* argv[0] must equal ``program`` exactly (case-insensitive, ``.exe`` /
  ``.com`` / ``.bat`` / ``.cmd`` suffix ignored);
* if ``subcommands`` is set, argv[1] must be one of them;
* trailing arguments must match ``arg_patterns`` **position by position**
  (one token per pattern; ``*`` matches a single token). ``arg_patterns``
  unset means *no* trailing arguments are allowed -- there is no
  "and then anything" shape;
* no argv token may appear in ``forbidden_args`` (e.g. ``/s``, ``-rf``);
* if ``allowed_cwds`` is set, the request cwd must sit under one of them.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, replace
from typing import Dict, List, Optional

from src.common.shell_value import (
    command_argv_or_none, cwd_roots_or_none, cwd_under_roots,
    description_or_none, forbidden_arg_hit, id_or_none, is_optional_flag,
    max_seconds_or_none, program_or_none, shell_flag, string_list_or_none,
    token_or_none)

from .models import HostCommandRequest, SandboxSpec

#: Program-name suffixes ignored when comparing argv[0] to ``program``.
_PROGRAM_SUFFIXES = (".exe", ".com", ".bat", ".cmd")


def _normalize_program(name: str) -> str:
    if type(name) is not str:
        return ""
    text = name.strip().lower()
    for suffix in _PROGRAM_SUFFIXES:
        if text.endswith(suffix):
            text = text[: -len(suffix)]
            break
    return text


def _tokenize(command: str) -> Optional[List[str]]:
    """Split a command into argv tokens; ``None`` when it cannot be split.

    Delegates to the single argv authority (host-check-d): the
    tokens judged here are exactly the tokens the executor runs,
    quotes removed and Windows backslashes intact.
    """
    return command_argv_or_none(command)




@dataclass(frozen=True)
class HostCommandCapability:
    """A scoped grant to run a class of host commands."""

    capability_id: str
    description: str = ""
    # Structured matching (all set fields must match):
    program: Optional[str] = None       # exact program name, e.g. "git"
    subcommands: Optional[List[str]] = None  # allowed argv[1] values; None = any
    arg_patterns: Optional[List[str]] = None  # per-position patterns for the
    # remaining tokens; None = no trailing arguments allowed
    forbidden_args: Optional[List[str]] = None  # tokens that must never appear
    allow_shell: bool = False           # may this grant cover use_shell=True?
    allowed_cwds: Optional[List[str]] = None  # cwd must sit under one of these
    max_seconds: Optional[float] = None  # recorded intent (executor may enforce)
    # Matching rules (all must match for the capability to apply):
    # DEPRECATED: whole-string glob (e.g. "git *"). Retired by anti-induction
    # §1 -- registering a capability that sets it raises ValueError unless
    # the catalog opted into allow_legacy_glob. Kept only so old call sites
    # fail loudly at registration instead of silently matching nothing.
    command_glob: Optional[str] = None  # e.g. "git *", "ls *"
    adapter: Optional[str] = None       # restrict to an adapter ("shell", ...)
    require_shell: Optional[bool] = None  # True/False/None(any)
    sandbox: Optional[SandboxSpec] = None
    # If True, even a match must be escalated to a human for approval (sovereignty).
    requires_approval: bool = False


class CapabilityCatalog:
    """Registry of granted capabilities. Empty by default => deny-all."""

    def __init__(self, *, allow_legacy_glob: bool = False) -> None:
        self._caps: Dict[str, HostCommandCapability] = {}
        # Only a real True opens the legacy glob hatch:
        # allow_legacy_glob="false" previously opened it.
        self._allow_legacy_glob = allow_legacy_glob is True
        #: True when this catalog mirrors the persisted allowlist file
        #: (``data/host_command_allowlist.json``). The broker auto-reloads
        #: such a catalog when the file changes, so an Owner edit takes
        #: effect on the next command without a restart.
        self.from_file: bool = False

    @classmethod
    def load_persisted(cls) -> "CapabilityCatalog":
        """从落盘白名单建能力目录（文件不存在/损坏 → 空目录，默认 DENY）。"""
        from .allowlist import load_capabilities

        catalog = cls()
        catalog.from_file = True
        for cap in load_capabilities():
            catalog.register(cap)
        return catalog

    def register(self, cap: HostCommandCapability) -> None:
        # Shape judgement (shell-check 2026-12-26): a grant whose
        # fields are garbage must never register -- a bare-string
        # forbidden_args previously split into characters so the
        # ban matched nothing, allow_shell="false" covered raw
        # shell, and a duplicate id silently overwrote the
        # earlier (narrower) grant.
        if not isinstance(cap, HostCommandCapability) \
                or id_or_none(cap.capability_id) is None:
            raise ValueError("capability_id must be a bounded token")
        if cap.capability_id.strip() in self._caps:
            raise ValueError(
                f"duplicate capability_id: {cap.capability_id!r}")
        if cap.program is not None and program_or_none(cap.program) is None:
            raise ValueError("program must be one program name, not a path")
        for field_name, value, cap_items in (
                ("subcommands", cap.subcommands, 64),
                ("arg_patterns", cap.arg_patterns, 64),
                ("forbidden_args", cap.forbidden_args, 128)):
            if value is not None and string_list_or_none(
                    value, max_items=cap_items) is None:
                raise ValueError(f"{field_name} must be a bounded string list")
        if cap.allowed_cwds is not None and cwd_roots_or_none(
                cap.allowed_cwds) is None:
            raise ValueError(
                "allowed_cwds must be bounded non-root directories")
        if not is_optional_flag(cap.require_shell):
            raise ValueError("require_shell must be true/false/null")
        if not isinstance(cap.allow_shell, bool) \
                or not isinstance(cap.requires_approval, bool):
            raise ValueError("allow_shell/requires_approval must be bool")
        if cap.adapter is not None and token_or_none(cap.adapter, 64) is None:
            raise ValueError("adapter must be a bounded token")
        if cap.max_seconds is not None and max_seconds_or_none(
                cap.max_seconds) is None:
            raise ValueError("max_seconds must be finite and bounded")
        if description_or_none(cap.description) is None:
            raise ValueError("description must be bounded text")
        if cap.sandbox is not None and not isinstance(
                cap.sandbox, SandboxSpec):
            raise ValueError("sandbox must be a SandboxSpec")
        if cap.command_glob is not None and not self._allow_legacy_glob:
            raise ValueError(
                "command_glob is retired (anti-induction §1): whole-string "
                f"fnmatch grants like {cap.command_glob!r} can bless dangerous "
                "arguments. Rewrite the grant structurally (program + "
                "subcommands + arg_patterns)."
            )
        # Store a judged copy (host-check-d): mutating the
        # caller's frozen grant afterwards (object.__setattr__)
        # must not rewrite the registered grant.
        # Judged list shapes stored (a bare string is ONE item,
        # never its characters -- list("-f") would split the ban).
        stored = replace(
            cap,
            capability_id=cap.capability_id.strip(),
            subcommands=(string_list_or_none(cap.subcommands, max_items=64)
                         if cap.subcommands is not None else None),
            arg_patterns=(string_list_or_none(
                cap.arg_patterns, max_items=64, dedupe=False)
                if cap.arg_patterns is not None else None),
            forbidden_args=(string_list_or_none(
                cap.forbidden_args, max_items=128)
                if cap.forbidden_args is not None else None),
            allowed_cwds=(cwd_roots_or_none(cap.allowed_cwds)
                          if cap.allowed_cwds is not None else None),
        )
        self._caps[stored.capability_id] = stored

    def revoke(self, capability_id: str) -> bool:
        judged = id_or_none(capability_id)
        if judged is None:
            return False
        return self._caps.pop(judged, None) is not None

    def all(self) -> List[HostCommandCapability]:
        return [replace(c) for c in self._caps.values()]

    def match(self, req: HostCommandRequest) -> List[HostCommandCapability]:
        """Return capabilities whose rules all match ``req`` (order-independent)."""
        return [replace(c) for c in self._caps.values()
                if self._matches(c, req)]

    def _matches(self, cap: HostCommandCapability, req: HostCommandRequest) -> bool:
        if not isinstance(req.command, str) \
                or not isinstance(req.adapter, str):
            return False
        use_shell = shell_flag(req.use_shell)
        if cap.adapter is not None and cap.adapter != req.adapter:
            return False
        if cap.require_shell is not None and (
                not isinstance(cap.require_shell, bool)
                or cap.require_shell != use_shell):
            return False
        if use_shell and not shell_flag(cap.allow_shell):
            return False
        # Legacy whole-string glob: only when the catalog explicitly opted in.
        if cap.command_glob is not None:
            if not self._allow_legacy_glob:
                return False
            if not fnmatch.fnmatch(req.command, cap.command_glob):
                return False
            return True
        # Structured matching: a program is mandatory; without one the grant
        # matches nothing (fail closed).
        if cap.program is None:
            return False
        argv = _tokenize(req.command)
        if not argv:
            return False
        if _normalize_program(argv[0]) != _normalize_program(cap.program):
            return False
        rest = argv[1:]
        if cap.subcommands is not None:
            subcommands = string_list_or_none(cap.subcommands, max_items=64)
            if subcommands is None or not rest:
                return False
            if rest[0].lower() not in {s.lower() for s in subcommands}:
                return False
            rest = rest[1:]
        if cap.arg_patterns is None:
            if rest:
                return False
        else:
            patterns = string_list_or_none(
                cap.arg_patterns, max_items=64, dedupe=False)
            if patterns is None or len(rest) != len(patterns):
                return False
            for token, pattern in zip(rest, patterns):
                if not fnmatch.fnmatch(token.lower(), pattern.lower()):
                    return False
        if cap.forbidden_args and forbidden_arg_hit(
                argv, cap.forbidden_args):
            return False
        if cap.allowed_cwds and not cwd_under_roots(
                req.cwd, cap.allowed_cwds):
            return False
        return True
