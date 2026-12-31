"""Shell / host-command shape judgement (shell check 2026-12-26).

Single authority for what may shape a host shell action beyond the
terminal face (``terminal_value`` owns argv/env/risk for the
terminal; ``session_value`` owns secret names and ids -- this
module delegates to both).

Before this, each host-command face read its own inputs loosely:
a list command crashed the danger classifier or executed as its
repr, ``use_shell="false"`` opened a real shell, a bare-string
``forbidden_args="-f"`` was split into characters so the ban never
matched, ``allow_shell="false"`` covered ``use_shell=True``, a
duplicate capability id silently overwrote the earlier grant, an
allowlist file with duplicate/over-limit entries loaded
last-one-wins, ``max_seconds=NaN`` validated, and an approval
granted for one Space/Bot/secret set matched the same command in
another Space with other secrets.  Write faces refuse (None /
caller raises); read faces clean garbage to empty/unknown and
never match a real grant, approval or root.
"""
from __future__ import annotations
from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS, finite_number_or_none, DOT_SEGMENTS

import math
import re
from typing import Any, List, Optional

from .redaction import contains_secret
from .session_value import secret_names_or_none, session_id_or_none
from .terminal_value import command_text_or_none, true_flag
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import TRUTHY_WORDS as _ENABLE_TRUE
detection_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_COMMAND_CHARS = 100_000
MAX_CAPABILITIES = 64
MAX_LIST_ITEMS = 128
MAX_ITEM_CHARS = 1024
MAX_DESCRIPTION_CHARS = 1000
MAX_SECONDS_CEILING = 3600.0

_PROGRAM_BAD = re.compile(r"[\s;|&`$<>(){}!\"'/\\]")
_TOKEN_BAD = re.compile(r"[\s\x00-\x1f\x7f]")


def shell_flag(value: Any) -> bool:
    """Only a real JSON True arms a shell / opens a grant."""
    return true_flag(value)


def optional_flag_or_none(value: Any) -> Optional[bool]:
    """True/False/None pass through; anything else is garbage."""
    if value is None or type(value) is bool:
        return value
    return None


def is_optional_flag(value: Any) -> bool:
    return value is None or type(value) is bool


def command_or_none(value: Any) -> Optional[str]:
    return command_text_or_none(value, MAX_COMMAND_CHARS)


def id_or_none(value: Any) -> Optional[str]:
    return session_id_or_none(value)


def optional_id_or_none(value: Any) -> Optional[str]:
    """Optional space/bot id: blank reads ``""``, garbage None."""
    if value is None or (type(value) is str and value == ""):
        return ""
    return session_id_or_none(value)


def actor_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    actor = value.strip()
    if not actor or len(actor) > 128 or _TOKEN_BAD.search(actor):
        return None
    return actor


def is_human_actor(value: Any) -> bool:
    actor = actor_or_none(value)
    return actor is not None and actor.casefold() == "human"


def token_or_none(value: Any, max_chars: int = 128) -> Optional[str]:
    if type(max_chars) is not int:
        return None
    if type(value) is not str:
        return None
    token = value.strip()
    if not token or len(token) > max_chars or _TOKEN_BAD.search(token):
        return None
    return token


def program_or_none(value: Any) -> Optional[str]:
    """A grant names one program, never a path or shell fragment."""
    program = token_or_none(value, 128)
    if program is None or program in DOT_SEGMENTS \
            or _PROGRAM_BAD.search(program):
        return None
    return program


#: Programs that execute arbitrary code from their arguments: a grant
#: for one of these without a locked argument template is a grant
#: for everything (allowlist-check 2026-12-27: only powershell/cmd
#: bare names were locked, so powershell.exe / bash / python / node
#: validated unlocked).  Single authority; allowlist delegates here.
_SHELL_HOST_PROGRAMS = frozenset({
    "powershell", "pwsh", "cmd", "bash", "sh", "zsh", "fish", "wsl",
    "python", "py", "node", "deno", "bun", "perl", "ruby", "php",
    "lua", "wscript", "cscript", "mshta", "rundll32", "regsvr32",
})
_PROGRAM_SUFFIXES = (".exe", ".com", ".bat", ".cmd", ".ps1")


def is_shell_host_program(value: Any) -> bool:
    """True for shell/interpreter hosts, any spelling of the name."""
    program = program_or_none(value)
    if program is None:
        return False
    name = program.lower()
    for suffix in _PROGRAM_SUFFIXES:
        if name.endswith(suffix):
            name = name[:-len(suffix)]
            break
    # Versioned interpreter names: python3 / python311 / python3.12.
    name = re.sub(r"^(python|perl|ruby|php|lua)[\d.]*$", r"\1", name)
    return name in _SHELL_HOST_PROGRAMS


def string_list_or_none(value: Any, *, max_items: int = MAX_LIST_ITEMS,
                        max_chars: int = MAX_ITEM_CHARS,
                        allow_bare: bool = True,
                        dedupe: bool = True) -> Optional[List[str]]:
    """Bounded single-line string list, or None.

    A bare string is ONE item, never its characters (the
    ``forbidden_args="-f"`` ban previously matched nothing).
    ``allow_bare=False`` is for persisted/JSON shapes, where a bare
    string is a corrupt entry, not a one-item list.
    """
    if type(max_items) is not int or type(max_chars) is not int:
        return None
    if value is None:
        return None
    if type(value) is str:
        if allow_bare is not True:
            return None
        items: List[Any] = [value]
    elif type(value) in (list, tuple):
        items = list(value[:max_items + 1])
    else:
        return None
    if len(items) > max_items:
        return None
    out: List[str] = []
    for item in items:
        if type(item) is not str:
            return None
        text = item.strip()
        if not text or len(text) > max_chars \
                or "\x00" in text or "\n" in text or "\r" in text:
            return None
        if not dedupe or text not in out:
            out.append(text)
    return out


def capabilities_or_none(value: Any) -> Optional[List[str]]:
    """Declared capability names: bare string is one, garbage None."""
    if value is None:
        return []
    if type(value) in (set, frozenset):
        if len(value) > MAX_CAPABILITIES:
            return None
        value = sorted(value, key=lambda v: str(type(v)))
    caps = string_list_or_none(
        value, max_items=MAX_CAPABILITIES, max_chars=128)
    if caps is None:
        return None
    if any(_TOKEN_BAD.search(cap) for cap in caps):
        return None
    return caps


def secret_names_judged(value: Any) -> Optional[List[str]]:
    return secret_names_or_none(value)


def max_seconds_or_none(value: Any) -> Optional[float]:
    """Grant/request duration ceiling: finite, (0, 3600]."""
    if value is None:
        return None
    number = finite_number_or_none(value)
    if number is None or number <= 0 \
            or number > MAX_SECONDS_CEILING:
        return None
    return number


def timeout_or_none(value: Any) -> Optional[float]:
    """Optional request timeout: None stays None, garbage None
    is indistinguishable -- callers check ``value is not None``
    first when they must refuse garbage."""
    return max_seconds_or_none(value)


def _is_root_only(path: str) -> bool:
    text = path.strip().replace("/", "\\")
    if text in ("", "\\"):
        return True
    return re.fullmatch(r"[A-Za-z]:\\?", text) is not None


def cwd_roots_or_none(value: Any, *, max_items: int = 32,
                      allow_bare: bool = True) -> Optional[List[str]]:
    """Allowed cwd roots: bounded, never a filesystem root.

    A root-only entry (``/``, ``\\``, ``C:\\``) would bless every
    absolute cwd after normalization, so it is refused outright.
    """
    if type(max_items) is not int:
        return None
    roots = string_list_or_none(
        value, max_items=max_items, max_chars=MAX_ITEM_CHARS,
        allow_bare=allow_bare)
    if roots is None:
        return None
    if any(_is_root_only(root) for root in roots):
        return None
    return roots


def description_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if type(value) is not str or len(value) > MAX_DESCRIPTION_CHARS \
            or "\x00" in value:
        return None
    return value


_RESERVED_METADATA = frozenset({
    "approval_id", "token", "access_token", "secret", "password",
    "dangerous", "big_action", "confirm_state",
})


def metadata_or_none(value: Any) -> Optional[dict]:
    """Caller metadata: reserved/sensitive keys never ride in.

    Broker-owned verdict keys (dangerous/big_action/confirm_state)
    and credential/approval keys are stripped, nested included, so
    a caller cannot forge a confirmed/safe state (shell-check-b).
    shell-check-g: exact containers only (evil hooks never run),
    bounded depth/nodes, secret-shaped values stripped.
    """
    if value is None:
        return {}
    budget = [512]

    def clean(node: Any, depth: int) -> Optional[Any]:
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            return None
        if node is None or type(node) in (bool, int):
            return node
        if type(node) is float:
            return node if math.isfinite(node) else None
        if type(node) is str:
            if len(node) > 4096 or "\x00" in node:
                return None
            return node
        if type(node) in (list, tuple):
            if len(node) > 128:
                return None
            out = []
            for item in node:
                cleaned = clean(item, depth + 1)
                if cleaned is None and item is not None:
                    return None
                out.append(cleaned)
            return out
        if type(node) is dict:
            if len(node) > 64:
                return None
            out = {}
            for key, item in node.items():
                if token_or_none(key) is None or contains_secret(key):
                    return None
                if key.casefold() in _RESERVED_METADATA:
                    continue
                if type(item) is str and contains_secret(item):
                    continue
                cleaned = clean(item, depth + 1)
                if cleaned is None and item is not None:
                    return None
                out[key] = cleaned
            return out
        return None

    if type(value) is not dict:
        return None
    result = clean(value, 0)
    return result if type(result) is dict else None


def request_fields_or_none(fields: dict) -> Optional[dict]:
    """Whole host-command request judged (shell-check-b).

    Direct construction same judgement as broker entry: garbage
    command/actor/flags/timeout never stores; bare strings are one
    capability/secret name; metadata reserved keys stripped.
    """
    if type(fields) is not dict:
        return None
    command = command_or_none(fields.get("command"))
    if command is None or not command.strip():
        return None
    actor = actor_or_none(fields.get("actor"))
    adapter = token_or_none(fields.get("adapter"), 64)
    source = token_or_none(fields.get("source"), 64)
    if actor is None or adapter is None or source is None:
        return None
    if type(fields.get("use_shell")) is not bool:
        return None
    cwd = fields.get("cwd")
    if cwd is not None and cwd_or_none(cwd) is None:
        return None
    caps = capabilities_or_none(fields.get("capabilities_required"))
    secrets = secret_names_judged(fields.get("secret_names"))
    metadata = metadata_or_none(fields.get("metadata"))
    space = optional_id_or_none(fields.get("space_id"))
    bot = optional_id_or_none(fields.get("bot_key"))
    if caps is None or secrets is None or metadata is None \
            or space is None or bot is None:
        return None
    timeout = fields.get("timeout_seconds")
    if timeout is not None:
        timeout = max_seconds_or_none(timeout)
        if timeout is None:
            return None
    correlation = fields.get("correlation_id")
    if correlation is not None and not (type(correlation) is str
                                        and correlation == ""):
        correlation = optional_token_or_none(correlation)
        if correlation is None:
            return None
    else:
        correlation = None
    return {
        "command": command, "actor": actor, "adapter": adapter,
        "use_shell": fields["use_shell"], "cwd": cwd,
        "capabilities_required": caps, "correlation_id": correlation,
        "metadata": metadata, "source": source, "space_id": space,
        "bot_key": bot, "secret_names": secrets,
        "timeout_seconds": timeout,
    }


def cwd_or_none(value: Any) -> Optional[str]:
    """Optional cwd: None stays, bounded NUL-free text only."""
    if value is None:
        return None
    if type(value) is not str or len(value) > 4096 or "\x00" in value:
        return None
    return value


def memory_bytes_or_none(value: Any) -> Optional[int]:
    if value is None:
        return None
    if type(value) is not int \
            or value <= 0 or value > (1 << 62):
        return None
    return value


def sandbox_fields_or_none(cwd: Any, network: Any, max_cpu_seconds: Any,
                           max_memory_bytes: Any, allowed_binaries: Any,
                           readonly_fs: Any) -> Optional[dict]:
    """Sandbox intent judged whole (host-check-b): false flags are
    garbage, never truthy riders; bare binary is one program."""
    if cwd is not None and cwd_or_none(cwd) is None:
        return None
    if type(network) is not bool or type(readonly_fs) is not bool:
        return None
    if max_cpu_seconds is not None \
            and max_seconds_or_none(max_cpu_seconds) is None:
        return None
    if max_memory_bytes is not None \
            and memory_bytes_or_none(max_memory_bytes) is None:
        return None
    binaries = None
    if allowed_binaries is not None:
        raw = string_list_or_none(allowed_binaries, max_items=128,
                                  max_chars=128)
        if raw is None or any(program_or_none(b) is None for b in raw):
            return None
        binaries = raw
    return {
        "cwd": cwd, "network": network,
        "max_cpu_seconds": (float(max_cpu_seconds)
                            if max_cpu_seconds is not None else None),
        "max_memory_bytes": max_memory_bytes,
        "allowed_binaries": binaries, "readonly_fs": readonly_fs,
    }


def sandbox_dict_clean(value: Any) -> Optional[dict]:
    """Read face: mutated garbage cleans to safe defaults."""
    if value is None:
        return None
    # Instance dict only: property hooks on a tampered object
    # never run (shell-check-g).
    stored = value if type(value) is dict else vars(value) \
        if hasattr(value, "__dict__") and type(vars(value)) is dict \
        else {}
    get = lambda k: stored.get(k)  # noqa: E731
    fields = sandbox_fields_or_none(
        get("cwd"), get("network"), get("max_cpu_seconds"),
        get("max_memory_bytes"), get("allowed_binaries"),
        get("readonly_fs"))
    if fields is not None:
        return fields
    return {
        "cwd": cwd_or_none(get("cwd")),
        "network": shell_flag(get("network")),
        "max_cpu_seconds": max_seconds_or_none(get("max_cpu_seconds")),
        "max_memory_bytes": memory_bytes_or_none(get("max_memory_bytes")),
        "allowed_binaries": (
            [b for b in (string_list_or_none(
                get("allowed_binaries"), max_items=128, max_chars=128)
                or []) if program_or_none(b) is not None] or None),
        "readonly_fs": shell_flag(get("readonly_fs")),
    }


def reason_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 4000 or "\x00" in value:
        return None
    return value


def optional_token_or_none(value: Any, max_chars: int = 128) -> Optional[str]:
    """Optional correlation/approval id: None/blank reads None."""
    if type(max_chars) is not int:
        return None
    if value is None or (type(value) is str and value == ""):
        return None
    return token_or_none(value, max_chars)


def command_argv_or_none(value: Any) -> Optional[List[str]]:
    """One argv judgement for grant matching, validation, execution.

    host-check-d: capability matching split with ``posix=False``
    (quotes kept, so ``"--force"`` never equalled the banned
    ``--force``) while the executor split POSIX-style (quotes
    stripped, ``--force`` executed) -- a quoted forbidden argument
    matched the grant and ran.  The executor's POSIX split also
    mangled unquoted Windows paths (``C:\\work`` -> ``C:work``),
    so classification missed ``C:\\...\\del.exe``.  This tokenizer
    is the single authority all three faces delegate to: quote
    delimiters are removed (concatenation joins, as executed),
    backslashes stay literal (Windows paths intact), an unclosed
    quote is garbage (None, fail closed).
    """
    if type(value) is not str or len(value) > MAX_COMMAND_CHARS:
        return None
    argv: List[str] = []
    token: List[str] = []
    started = False
    quote: Optional[str] = None
    for ch in value:
        if quote is not None:
            if ch == quote:
                quote = None
            else:
                token.append(ch)
            continue
        if ch in ("'", '"'):
            quote = ch
            started = True
        elif ch.isspace():
            if started:
                argv.append("".join(token))
                token, started = [], False
        else:
            token.append(ch)
            started = True
    if quote is not None:
        return None
    if started:
        argv.append("".join(token))
    return argv


_SHORT_CLUSTER = re.compile(r"^-([A-Za-z]+)$")


def forbidden_arg_hit(argv: Any, forbidden: Any) -> bool:
    """Banned argument judgement incl. equivalent spellings.

    host-check-d: exact-token comparison let ``-fr`` and
    ``-r -f`` past a ``-rf`` ban and ``--force=true`` past a
    ``--force`` ban.  A banned long flag matches its ``=value``
    form; a banned short cluster matches any cluster (or union
    of clusters) carrying all its letters; a banned single short
    flag matches any cluster carrying it.  ``--force-with-lease``
    is a different flag and never matches ``--force``.
    """
    if type(argv) not in (list, tuple) or len(argv) > 10000:
        return True  # garbage argv: fail closed
    tokens = [t.lower() for t in argv if type(t) is str]
    banned = string_list_or_none(forbidden, max_items=128)
    if banned is None:
        return True  # garbage ban list: fail closed
    clusters = [m.group(1) for t in tokens
                if (m := _SHORT_CLUSTER.match(t))]
    cluster_union = set("".join(clusters))
    for raw in banned:
        ban = raw.lower()
        if ban in tokens:
            return True
        if ban.startswith("--") and any(
                t.startswith(ban + "=") for t in tokens):
            return True
        match = _SHORT_CLUSTER.match(ban)
        if match and set(match.group(1)) <= cluster_union:
            return True
    return False


def _cwd_segments(value: Any) -> Optional[tuple]:
    """(kind, segments) lexical path judgement, ``..`` folded.

    Kind distinguishes drive-absolute / drive-relative / rooted /
    relative so a relative root never blesses an absolute cwd.
    Exact text only: subclass hooks never run.
    """
    if type(value) is not str or not value.strip() \
            or len(value) > 4096 or "\x00" in value:
        return None
    text = value.strip().replace("/", "\\").lower()
    kind = "relative"
    if re.match(r"^[a-z]:", text):
        kind = "drive-absolute" if text[2:3] == "\\" else "drive-relative"
    elif text.startswith("\\"):
        kind = "rooted"
    parts: List[str] = []
    for part in text.split("\\"):
        if part in EMPTY_OR_DOT_SEGMENTS:
            continue
        if part == "..":
            # Never pop the drive/root anchor segment.
            if parts and not re.fullmatch(r"[a-z]:", parts[-1]) \
                    and parts[-1] != "..":
                parts.pop()
            elif kind == "relative":
                parts.append("..")
            continue
        parts.append(part)
    return kind, tuple(parts)


def cwd_under_roots(value: Any, roots: Any) -> bool:
    """True only when the folded cwd sits under a folded root.

    host-check-d: prefix comparison let ``C:\\work\\..\\evil``
    and ``/home/u/work/../../etc`` under their roots.
    """
    judged = _cwd_segments(value)
    if judged is None:
        return False
    kind, parts = judged
    judged_roots = cwd_roots_or_none(roots)
    if judged_roots is None:
        return False
    for root in judged_roots:
        root_judged = _cwd_segments(root)
        if root_judged is None:
            continue
        root_kind, root_parts = root_judged
        if root_kind != kind or not root_parts:
            continue
        if parts[:len(root_parts)] == root_parts:
            return True
    return False


_ENABLE_KNOWN = _ENABLE_TRUE | {"false", "0", "no", "off", "disabled",
                                "enabled"}


def enablement_flag(value: Any) -> bool:
    """Host-command arming switch: exact bounded opt-in text only.

    host-check-d: a str subclass crashed ``parse_enablement``
    through strip/lower hooks (secret riding the exception).
    """
    if type(value) is not str or len(value) > 64:
        return False
    return value.strip().lower() in _ENABLE_TRUE


def enablement_echo(value: Any) -> str:
    """Echo only known switch spellings, never raw env text."""
    if type(value) is not str or len(value) > 64:
        return ""
    word = value.strip().lower()
    return word if word in _ENABLE_KNOWN else ""


def detection_command_or_none(value: Any) -> Optional[str]:
    """Exact command text for the approval-detection scanners.

    shell-check-f: a list/dict command crashed the heredoc
    maskers or read as fake-empty (no bodies), and an evil str
    subclass ran its hooks inside the scanner.  Exact ``str``
    only, no length cap here (the parser budget bounds scan
    work; long legitimate scripts must still scan), NUL and
    lone surrogates can never reach a shell.
    """
    if type(value) is not str or "\x00" in value:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def token_start_or_none(value: Any, length: Any) -> Optional[int]:
    """Exact in-range lexer start; -1/True never wrap/fabricate."""
    if type(value) is not int or type(length) is not int:
        return None
    if value < 0 or value > length:
        return None
    return value


def shell_names_re_or_none(value: Any) -> Optional[str]:
    """Exact bounded shell-names pattern text for scan sources."""
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if "\x00" in value:
        return None
    return value
