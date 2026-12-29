"""Companion host-mode judgement: sole authority.

Design learned from ccch1mneyyy/dsh-Go (core AGPL-3.0, sdk/ and
examples/ MIT; restricted core, design only, no code copied):
a phone companion picks local engine, remote host, or remote-only
(no local engine installed), switches hosts in one tap, and pairs
to a remote over an end-to-end encrypted channel with no port
forwarding. Jarvis hardens the edges dsh-Go leaves soft: a remote
mode is refused unless the host is paired AND the channel is
encrypted, switching hosts never orphans a task still running on
the current host, and usage stats are off by default -- only an
exact True opt-in may send (dsh-Go ships stats on by default).
Garbage input reads None, never defaults to remote.
"""

import re as _re

_MODES = ("local", "remote", "remote_only")


def _exact_bool(value):
    return value if type(value) is bool else None


def judged_host_mode(mode=None, paired=None, encrypted=None):
    """Return the mode, refuse, or None on garbage."""
    flags = [_exact_bool(v) for v in (paired, encrypted)]
    if mode not in _MODES or any(v is None for v in flags):
        return None
    paired, encrypted = flags
    if mode != "local" and not (paired and encrypted):
        return "refuse"
    return mode


def host_switch_may_run(current=None, target=None, paired=None,
                        encrypted=None, task_running=None):
    """Switch only to a judged mode, never orphaning a live task."""
    if _exact_bool(task_running) is None:
        return False
    if judged_host_mode(target, paired, encrypted) != target:
        return False
    if current not in _MODES:
        return False
    return not (task_running and target != current)


def stats_may_send(opt_in=None):
    """Usage stats: exact True opt-in only, default off."""
    return opt_in is True


# --- React Native audit (queue 104, 2026-12-29): native module
# admission. RN (MIT design) new architecture: TurboModules are
# lazy host objects whose JS<->native contract is a typed Codegen
# spec (signature mismatch = build error), and since 0.82 the
# legacy async bridge no longer ships. Jarvis judgement for any
# phone-companion native module is stricter: typed spec required,
# legacy-bridge modules refused by name, eager load refused,
# undeclared permission refused, sensitive effects (payment/
# delete/publish/terminal/outbound) never load direct -- they go
# through the approval gate. Garbage reads None, never loads.

_MODULE_RE = _re.compile(r"[A-Z][A-Za-z0-9]{0,63}")
_MODULE_ARCHS = ("new", "legacy_bridge")
_MODULE_EFFECTS = ("read", "write", "sensitive")


def judged_native_module_admission(module=None, spec_typed=None,
                                   arch=None, lazy=None,
                                   effect=None,
                                   permission_declared=None):
    """Named verdict for admitting a native module to the companion.

    Exact module name, exact bools, new/legacy_bridge arch,
    read/write/sensitive effect. Anything else -> None.
    """
    if type(module) is not str or not _MODULE_RE.fullmatch(module):
        return None
    flags = [_exact_bool(v) for v in
             (spec_typed, lazy, permission_declared)]
    if any(v is None for v in flags):
        return None
    if arch not in _MODULE_ARCHS or effect not in _MODULE_EFFECTS:
        return None
    spec_typed, lazy, permission_declared = flags
    if not spec_typed:
        return "refuse_untyped_spec"
    if arch == "legacy_bridge":
        return "refuse_legacy_bridge"
    if not lazy:
        return "refuse_eager_load"
    if not permission_declared:
        return "refuse_undeclared_permission"
    if effect == "sensitive":
        return "refuse_sensitive_needs_approval"
    return "allow_module"


def native_module_may_load(**kwargs):
    return judged_native_module_admission(**kwargs) == "allow_module"
