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
    characters; keep only judged lines, newest bounded.

    Secret command lines mask like the terminal history face
    (history-check-b); evil list subclasses never iterate and
    the scan is bounded to the newest window.
    """
    if type(value) not in (list, tuple):
        return []
    from .history_value import _secret
    out = []
    for item in value[-MAX_HISTORY * 4:]:
        line = line_or_none(item)
        if line is None:
            continue
        out.append("[redacted]" if _secret(line) else line)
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


# --- shell-check-e 2026-12-27: verdict backfill shapes ---
# Tampered verdicts reached the caller unjudged: history
# start=-1 wrapped to the last entry with fake counts, help
# detail with no command crashed, garbage actions fell
# through to set/execute/help branches, record="false"
# recorded and counted, fake status/vars counts and a
# container exit_code rode out. Only exact TS shapes
# consistent with the staged facts pass; garbage reads
# None and the client refuses neutrally, fail-closed.


def _exact_int(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value


def _err_fact(params: dict, key: str) -> bool:
    value = params.get(key)
    return type(value) is str and bool(value)


def _raise_verdict(params: dict, verdict: dict,
                   sources: dict) -> Optional[dict]:
    source = verdict.get("source")
    if set(verdict) - {"action", "source", "record"}:
        return None
    if type(source) is not str or source not in sources:
        return None
    if not _err_fact(params, sources[source]):
        return None
    return verdict


def shell_cli_verdict_or_none(method: Any, params: Any,
                              verdict: Any) -> Optional[dict]:
    """Exact TS verdict shape consistent with staged facts."""
    if type(params) is not dict or type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if method == "execute_plan":
        sources = {"strip": "strip_error", "empty": "empty_error",
                   "split": "split_error",
                   "parts0": "parts0_error",
                   "lower": "lower_error",
                   "args_slice": "args_slice_error",
                   "get": "get_error",
                   "cmd_truthy": "cmd_truthy_error"}
        if action == "raise":
            if _raise_verdict(params, verdict, sources) is None:
                return None
            record = verdict.get("record")
            if type(record) is not bool:
                return None
            early = verdict["source"] in ("strip", "empty")
            return verdict if record is not early else None
        if action == "empty":
            if set(verdict) != {"action"}:
                return None
            return verdict if params.get(
                "stripped_empty") is True else None
        if action in ("unknown", "call"):
            if set(verdict) != {"action", "record"} \
                    or verdict.get("record") is not True:
                return None
            present = params.get("cmd_present") is True
            if (action == "call") is not present:
                return None
            return verdict
        return None
    if method == "execute_wrap":
        if set(verdict) != {"action"}:
            return None
        expected = "wrap_error" if params.get(
            "handler_error") is True else "result"
        return verdict if action == expected else None
    if method == "help":
        if action == "raise":
            return _raise_verdict(params, verdict, {
                "args": "args_error", "target": "target_error",
                "target_truthy": "target_truthy_error",
                "entries": "entries_error",
                "sort": "sort_error"})
        if action == "detail":
            entry = _exact_int(verdict.get("entry"))
            if set(verdict) != {"action", "entry"} \
                    or entry is None or entry < 0 \
                    or params.get("target_present") is not True \
                    or entry != _exact_int(
                        params.get("target_match")):
                return None
            return verdict
        if action == "unknown":
            if set(verdict) != {"action"} \
                    or params.get("args_truthy") is not True:
                return None
            return verdict
        if action != "list" or set(verdict) != {
                "action", "total", "groups"}:
            return None
        entries = params.get("entries")
        groups = verdict.get("groups")
        total = _exact_int(verdict.get("total"))
        if type(entries) is not list or type(groups) is not list \
                or total is None:
            return None
        name_tokens: set = set()
        cat_of: dict = {}
        for entry in entries:
            if type(entry) is not dict:
                return None
            name = _exact_int(entry.get("name_token"))
            cat = _exact_int(entry.get("cat_token"))
            if name is None or cat is None:
                return None
            if name not in name_tokens:
                name_tokens.add(name)
                cat_of[name] = cat
        seen: set = set()
        seen_cats: set = set()
        for group in groups:
            if type(group) is not dict or set(group) != {
                    "cat_token", "name_tokens"}:
                return None
            cat = _exact_int(group.get("cat_token"))
            names = group.get("name_tokens")
            if cat is None or cat in seen_cats \
                    or type(names) is not list or not names:
                return None
            seen_cats.add(cat)
            for name in names:
                if _exact_int(name) is None or name in seen \
                        or cat_of.get(name) != cat:
                    return None
                seen.add(name)
        if seen != name_tokens or total != len(name_tokens):
            return None
        return verdict
    if method == "history":
        if action == "raise":
            return _raise_verdict(params, verdict, {
                "args": "args_error", "limit": "limit_error",
                "len": "len_error"})
        if action != "slice" or set(verdict) != {
                "action", "start", "count", "total"}:
            return None
        start = _exact_int(verdict.get("start"))
        count = _exact_int(verdict.get("count"))
        total = _exact_int(verdict.get("total"))
        history_len = _exact_int(params.get("history_len"))
        if None in (start, count, total) or history_len is None:
            return None
        if total != max(0, history_len) or not 0 <= start <= total \
                or count != total - start:
            return None
        return verdict
    if method == "set":
        if action == "raise":
            return _raise_verdict(params, verdict, {
                "args_len": "args_len_error"})
        args_len = _exact_int(params.get("args_len"))
        if set(verdict) != {"action"} or args_len is None:
            return None
        if action == "usage":
            return verdict if args_len < 2 else None
        if action == "set":
            return verdict if args_len >= 2 else None
        return None
    if method == "unimplemented":
        if action == "raise":
            return _raise_verdict(params, verdict, {
                "args": "args_error", "first": "first_error"})
        if set(verdict) != {"action"}:
            return None
        truthy = params.get("args_truthy") is True
        if action == "help":
            ok = not truthy or params.get(
                "first_eq_help") is True
            return verdict if ok else None
        if action == "not_implemented":
            ok = truthy and params.get(
                "first_eq_help") is not True
            return verdict if ok else None
        return None
    if method == "assemble":
        kind = params.get("kind")
        if verdict.get("shape") != kind:
            return None
        if kind == "status":
            if set(verdict) != {"shape", "commands_executed",
                                "history_size",
                                "variables_count", "running"}:
                return None
            for key in ("history_size", "variables_count"):
                if _exact_int(verdict.get(key)) is None \
                        or verdict[key] != _exact_int(
                            params.get(key)):
                    return None
            if type(verdict.get("running")) is not bool \
                    or verdict["running"] is not (
                        params.get("running") is True):
                return None
            return verdict
        if kind == "exit":
            if set(verdict) != {"shape", "running",
                                "commands_executed"} \
                    or verdict.get("running") is not False:
                return None
            return verdict
        if kind == "vars":
            if set(verdict) != {"shape", "count"} \
                    or _exact_int(verdict.get("count")) is None \
                    or verdict["count"] != _exact_int(
                        params.get("count")):
                return None
            return verdict
        if kind in ("echo", "clear", "time", "info",
                    "whoami", "version"):
            return verdict if set(verdict) == {"shape"} else None
        return None
    if method == "handle_plan":
        if action == "raise":
            return _raise_verdict(params, verdict, {
                "truthy": "truthy_error",
                "eq_start": "eq_start_error",
                "eq_exec": "eq_exec_error",
                "eq_history": "eq_history_error",
                "eq_help": "eq_help_error"})
        if set(verdict) != {"action"}:
            return None
        truthy = params.get("truthy") is True
        if action == "interactive":
            ok = not truthy or params.get("eq_start") is True
            return verdict if ok else None
        if action in ("exec", "history", "help"):
            return verdict if truthy and params.get(
                "eq_" + action) is True else None
        if action == "unknown":
            ok = truthy and not any(
                params.get(key) is True for key in (
                    "eq_start", "eq_exec", "eq_history",
                    "eq_help"))
            return verdict if ok else None
        return None
    if method == "handle_outcome":
        expected = {"ok": (0, "result"),
                    "value_error": (1, "error"),
                    "unknown": (1, "unknown")}
        outcome = params.get("outcome")
        if type(outcome) is not str or outcome not in expected \
                or set(verdict) != {"exit_code", "print_kind"}:
            return None
        code, print_kind = expected[outcome]
        if _exact_int(verdict.get("exit_code")) != code \
                or verdict.get("print_kind") != print_kind:
            return None
        return verdict
    return None
