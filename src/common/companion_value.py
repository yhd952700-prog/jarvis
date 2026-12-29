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
