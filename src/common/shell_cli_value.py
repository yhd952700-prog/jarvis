"""CLI REPL shell shape judgement (shell check c 2026-12-26).

Single authority for the interactive shell face
(``src/cli/shell_commands.py``); command text judgement
delegates to ``terminal_value``, description/token shapes to
``shell_value``.  Host-command shell shapes stay in
``shell_value`` -- this module never re-judges them.

Before this, bare-string args split into characters
(``echo 'abc'`` -> ``'a b c'``, ``agent 'help'`` -> ``'h'``),
container args crashed or rode out as repr, ``ShellCommand``
direct construction stored garbage and broke help for every
command, ``vars`` returned the live dict so caller mutation
rewrote session state, tampered history/variables/count rode
out or crashed, and variable names/values/history were
unbounded.  Write faces refuse (None / caller error dict);
read faces clean garbage to empty/zero.
"""
from __future__ import annotations

import re
from typing import Any, List, Optional

from .shell_value import description_or_none, token_or_none
from .terminal_value import command_text_or_none

MAX_ARGS = 128
MAX_ARG_CHARS = 8192
MAX_LINE_CHARS = 100_000
MAX_VAR_NAME_CHARS = 128
MAX_VAR_VALUE_CHARS = 8192
MAX_VARIABLES = 256
MAX_HISTORY = 1000
MAX_ALIASES = 16

_VAR_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_COMMAND_NAME = re.compile(r"^[A-Za-z0-9_?][A-Za-z0-9_-]*$|^\?$")


def line_or_none(value: Any) -> Optional[str]:
    """One REPL command line: bounded, NUL/surrogate free."""
    return command_text_or_none(value, MAX_LINE_CHARS)


def args_or_none(value: Any) -> Optional[List[str]]:
    """Handler args: a bare string is ONE argument, never its
    characters; containers/oversize/NUL/surrogates refuse."""
    if isinstance(value, str):
        items: List[Any] = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return None
    if len(items) > MAX_ARGS:
        return None
    out: List[str] = []
    for item in items:
        text = command_text_or_none(item, MAX_ARG_CHARS)
        if text is None:
            return None
        out.append(text)
    return out


def var_name_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) \
            or len(value) > MAX_VAR_NAME_CHARS \
            or not _VAR_NAME.match(value):
        return None
    return value


def var_value_or_none(value: Any) -> Optional[str]:
    return command_text_or_none(value, MAX_VAR_VALUE_CHARS)


def variables_clean(value: Any) -> dict:
    """Read face: only judged name->value pairs, a fresh copy."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in value.items():
        name = var_name_or_none(key)
        text = var_value_or_none(item)
        if name is not None and text is not None:
            out[name] = text
        if len(out) >= MAX_VARIABLES:
            break
    return out


def history_clean(value: Any) -> List[str]:
    """Read face: a bare string is garbage, never its
    characters; keep only judged lines, newest bounded."""
    if not isinstance(value, (list, tuple)):
        return []
    out = [line for line in
           (line_or_none(item) for item in value)
           if line is not None]
    return out[-MAX_HISTORY:]


def count_or_zero(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0:
        return 0
    return min(value, 10 ** 12)


def text_or_empty(value: Any, max_chars: int = 128) -> str:
    text = command_text_or_none(value, max_chars)
    return text if text is not None else ""


def command_fields_or_none(name: Any, description: Any,
                           handler: Any, aliases: Any,
                           category: Any) -> Optional[dict]:
    """ShellCommand direct construction judged whole: name and
    aliases normalize lower (lookup lowercases), handler must
    be callable, aliases bare string is one."""
    if not isinstance(name, str) or len(name) > 64 \
            or not _COMMAND_NAME.match(name):
        return None
    desc = description_or_none(description)
    if desc is None or not callable(handler):
        return None
    if isinstance(aliases, str):
        alias_items: List[Any] = [aliases]
    elif isinstance(aliases, (list, tuple)):
        alias_items = list(aliases)
    elif aliases is None:
        alias_items = []
    else:
        return None
    if len(alias_items) > MAX_ALIASES:
        return None
    clean_aliases: List[str] = []
    for alias in alias_items:
        if not isinstance(alias, str) or len(alias) > 64 \
                or not _COMMAND_NAME.match(alias):
            return None
        lowered = alias.lower()
        if lowered not in clean_aliases:
            clean_aliases.append(lowered)
    cat = token_or_none(category, 64)
    if cat is None:
        return None
    return {
        "name": name.lower(), "description": desc,
        "handler": handler, "aliases": clean_aliases,
        "category": cat,
    }


# --- shell-check-d 2026-12-27: dual-engine adapter shapes ---
# shell_cli_judgement envelope/build/unwrap/client/sidecar/
# judge took tampered shapes straight through: container
# space str()-repr (secret included) into the IPC envelope,
# huge space rode, unhashable method crashed, unknown method
# echoed, bare params crashed, secret params rode, non-mapping
# response crashed unwrap while container error repr rode,
# transport/sidecar exceptions echoed raw, garbage envelopes
# touched the sidecar, non-mapping outcome crashed.
# Judgement delegates to failure_value; garbage fails closed.


def judged_shell_cli_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_shell_cli_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_shell_cli_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None.

    The help facts carry name_token/cat_token equality tokens
    (plain ints, never credentials); the generic secret cleaner
    would drop them and collapse help grouping, so they survive
    as numeric facts via token_value's cleaner.
    """
    from src.common.token_value import judged_token_params
    return judged_token_params(
        value, extra_numeric_keys={"name_token", "cat_token"})


def shell_cli_error_parts(error: Any) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "shell-cli core refused"
    return parts
