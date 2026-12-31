"""Browser shape judgement sole authority (browser-check).

Session/approval/submit decisions stay with
``src.ai.tools.browser_tools``; this module only judges shapes at
its boundaries. Before this, garbage meta crashed sensitive
classification (and a list ``type`` read not-sensitive), container
URLs/selectors/values crashed raw or echoed repr into errors,
bool tab/element indexes acted as index 1, a container fill value
was held as a list secret and crashed redaction after filling,
host dispatch ``str()``-ified identity (space ``0`` silently
dropped Space isolation, agent ``123`` became session ``"123"``),
approval consume received repr ``def_id``, and secret-hold
redaction missed dict keys, sets and bytes. Identity judgement
delegates to ``session_value``; bounded text to ``action_value``.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Optional

from .action_value import text_or_none
from .session_value import session_id_or_none

MAX_URL_CHARS = 8192
MAX_SELECTOR_CHARS = 4096
MAX_VALUE_CHARS = 100_000
MAX_LABEL_CHARS = 512
MAX_PATH_CHARS = 4096


def _has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def browser_text_or_none(value: Any,
                         max_chars: int = MAX_VALUE_CHARS) -> Optional[str]:
    """Bounded real text or None; surrogates/NUL never ride.

    Exact str only (browser-check-c): a str subclass hooks
    (``__len__``/``strip``) crashed judgement and threw secrets.
    """
    if type(value) is not str or type(max_chars) is not int \
            or not 0 < max_chars <= 1_000_000:
        return None
    text = text_or_none(value, max_chars)
    if text is None or _has_surrogate(text):
        return None
    return text


def label_or_none(value: Any,
                  max_chars: int = MAX_LABEL_CHARS) -> Optional[str]:
    """Single-line bounded label (selector/state/action/approval)."""
    text = browser_text_or_none(value, max_chars)
    if text is None:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def selector_or_none(value: Any) -> Optional[str]:
    """Selector text; empty reads None (absent), garbage None too.

    Callers distinguish absent (``""``/None input) from garbage by
    checking the raw input first when both are refused anyway.
    """
    text = browser_text_or_none(value, MAX_SELECTOR_CHARS)
    if text is None or not text.strip():
        return None
    return text


def url_or_none(value: Any) -> Optional[str]:
    text = browser_text_or_none(value, MAX_URL_CHARS)
    if text is None:
        return None
    text = text.strip()
    if not text or any(ord(ch) <= 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def index_or_none(value: Any) -> Optional[int]:
    """True non-negative int index; bool/float/str never act."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= 100_000 else None


def wrapper_index_or_none(value: Any) -> Optional[int]:
    """Tool-face index: -1/None means absent, garbage reads -2.

    Returning -2 (impossible index) lets callers refuse garbage
    instead of silently treating it as absent.
    """
    if value is None or (type(value) is int and value == -1):
        return None
    index = index_or_none(value)
    return index if index is not None else -2


def timeout_ms_or_none(value: Any, default: int = 5000) -> Optional[int]:
    """Finite numeric timeout clamped 100..30000, or None garbage."""
    if value is None:
        return default
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    return max(100, min(int(value), 30_000))


def path_or_none(value: Any) -> Optional[Path]:
    """Real filesystem path (str/PathLike-of-str) or None."""
    if type(value) is str or isinstance(value, os.PathLike):
        try:
            raw = os.fspath(value)
        except Exception:
            return None
        if type(raw) is not str:
            return None
        text = browser_text_or_none(raw, MAX_PATH_CHARS)
        if text is None or not text.strip():
            return None
        return Path(text)
    return None


def identity_or_none(value: Any) -> Optional[str]:
    """Space/agent/bot identity; delegates to session_value."""
    return session_id_or_none(value)


def record_text_or_empty(value: Any,
                         max_chars: int = MAX_LABEL_CHARS) -> str:
    """Stored-record text field: garbage reads empty, never repr."""
    text = label_or_none(value, max_chars)
    return text.strip() if text else ""


def meta_text_or_none(value: Any) -> Optional[str]:
    """Field-metadata text; garbage reads None (fail-closed)."""
    if value is None:
        return ""
    return browser_text_or_none(value, MAX_LABEL_CHARS)


# --- browser-check-b: page/download/storage/summary exit shapes ---
MAX_TITLE_CHARS = 512
MAX_FAILURE_CHARS = 200
MAX_SCREENSHOT_BYTES = 32 * 1024 * 1024
MAX_STORAGE_STATE_BYTES = 16 * 1024 * 1024
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def page_url_or_empty(value: Any) -> str:
    """Page-reported URL: bounded text or empty, never container repr."""
    return url_or_none(value) or ""


def page_title_or_empty(value: Any) -> str:
    text = browser_text_or_none(value, MAX_TITLE_CHARS)
    if text is None or any(ord(c) < 32 or ord(c) == 127 for c in text):
        return ""
    return text


def http_status_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 100 <= value <= 599 else None


def list_len_or_zero(value: Any) -> int:
    return len(value) if type(value) is list else 0


def failure_text_or_empty(value: Any) -> str:
    """Bounded first-line failure text; garbage reads empty."""
    if type(value) is not str:
        return ""
    first = value.splitlines()[0] if value.splitlines() else ""
    text = browser_text_or_none(first.strip(), MAX_FAILURE_CHARS)
    return text or ""


def judged_links(value: Any) -> Optional[list]:
    """Link list from page JS; non-list reads None (fail-closed)."""
    if type(value) is not list:
        return None
    out = []
    for item in value[:50]:
        if type(item) is not dict:
            continue
        out.append({
            "text": page_title_or_empty(item.get("text"))[:120],
            "href": page_url_or_empty(item.get("href")),
        })
    return out


_ELEMENT_TEXT_FIELDS = (
    "tag", "type", "text", "label", "role", "name", "placeholder",
    "autocomplete", "name_attr", "id_attr",
)


def judged_elements(value: Any) -> Optional[list]:
    """Element snapshot from page JS; non-list reads None."""
    if type(value) is not list:
        return None
    out = []
    for pos, item in enumerate(value[:100]):
        if type(item) is not dict:
            continue
        entry = {f: page_title_or_empty(item.get(f))[:512]
                 for f in _ELEMENT_TEXT_FIELDS}
        entry["index"] = index_or_none(item.get("index"))
        if entry["index"] is None:
            entry["index"] = pos
        entry["href"] = page_url_or_empty(item.get("href"))
        entry["selector"] = selector_or_none(item.get("selector")) or ""
        entry["submit"] = item.get("submit") is True
        entry["disabled"] = item.get("disabled") is True
        out.append(entry)
    return out


def download_record_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    size = value.get("size_bytes")
    if type(size) is not int or size < 0:
        size = None
    return {
        "filename": label_or_none(value.get("filename")) or "download",
        "url": page_url_or_empty(value.get("url")),
        "saved": value.get("saved") is True,
        "path": browser_text_or_none(value.get("path"), MAX_PATH_CHARS) or "",
        "size_bytes": size,
        "failure": failure_text_or_empty(value.get("failure")),
    }


def judged_downloads(value: Any) -> list:
    if type(value) is not list:
        return []
    return [r for r in (download_record_or_none(v) for v in value[-50:])
            if r is not None]


def evidence_entry_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    ts = value.get("ts")
    if type(ts) not in (int, float) \
            or (type(ts) is float and not math.isfinite(ts)):
        ts = 0
    entry = {"ts": ts,
             "action": label_or_none(value.get("action"), 64) or "",
             "ok": value.get("ok") is True}
    for key, val in list(value.items())[:20]:
        if key in entry or label_or_none(key, 64) is None:
            continue
        if type(val) is bool or val is None:
            entry[key] = val
        elif type(val) is int and abs(val) <= 10 ** 12:
            entry[key] = val
        elif type(val) is str:
            text = browser_text_or_none(val, MAX_URL_CHARS)
            if text is not None:
                entry[key] = text
    return entry


def judged_evidence(value: Any) -> list:
    if type(value) is not list:
        return []
    return [e for e in (evidence_entry_or_none(v) for v in value[-200:])
            if e is not None]


def screenshot_png_or_none(value: Any) -> Optional[bytes]:
    if type(value) not in (bytes, bytearray):
        return None
    data = bytes(value)
    if not (len(_PNG_MAGIC) <= len(data) <= MAX_SCREENSHOT_BYTES):
        return None
    return data if data.startswith(_PNG_MAGIC) else None


def run_timeout_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    return max(0.1, min(float(value), 300.0))


def chosen_values(value: Any) -> list:
    if type(value) is not list:
        return []
    return [t for t in (browser_text_or_none(v, 4096) for v in value[:20])
            if t is not None]


def page_like_or_none(value: Any) -> Any:
    """Page-factory result must look like a page, not fake started."""
    if value is None or isinstance(value, (str, bytes, bytearray,
                                           list, tuple, dict, set,
                                           int, float, bool)):
        return None
    try:
        if not callable(getattr(value, "title", None)):
            return None
        if not callable(getattr(value, "locator", None)):
            return None
        if not hasattr(value, "url"):
            return None
    except Exception:
        return None
    return value


# --- browser-check-c: bool verdicts / href / count / absence ---
def is_absent(value: Any) -> bool:
    """Absent optional field: None or exact empty str.

    ``value in ("", None)`` ran evil ``__eq__`` hooks; a garbage
    identity compared equal to "" and silently dropped isolation.
    """
    return value is None or (type(value) is str and value == "")


def submit_verdict_or_none(value: Any) -> Optional[bool]:
    """Page JS submit verdict: exact True/False only.

    ``bool([])``/``bool("")`` read a submit control as ordinary
    (click bypassed approval) and ``bool("false")`` read a delete
    button as a submit control (approved submit clicked it).
    """
    return value if type(value) is bool else None


def consume_verdict(value: Any) -> bool:
    """Approval consume verdict: only exact True consumed.

    ``bool("false")`` submitted without consuming the approval,
    so one approval could be replayed.
    """
    return value is True


_BLOCKED_SCHEMES = ("javascript:", "data:", "file:", "vbscript:")


def href_blocked(value: Any) -> bool:
    """Click href scheme judgement, fail-closed on garbage.

    Browsers strip ASCII tab/newline and leading C0 controls from
    URLs, so ``java\nscript:``/``\x01javascript:`` execute as
    javascript: while a naive startswith missed them.  Non-text
    hrefs cannot be proven safe and block the click.
    """
    if value is None or (type(value) is str and value == ""):
        return False
    if type(value) is not str or len(value) > MAX_URL_CHARS:
        return True
    compact = "".join(
        ch for ch in value if ord(ch) > 32 and ord(ch) != 127)
    return compact.lower().startswith(_BLOCKED_SCHEMES)


def locator_count_or_none(value: Any) -> Optional[int]:
    """Locator count: exact non-negative int or None.

    count=-1/True passed the strict-locator gate and acted on an
    unproven element; count="1" crashed raw.
    """
    if type(value) is not int:
        return None
    return value if 0 <= value <= 100_000 else None


def exact_choice_or_none(value: Any, choices: tuple) -> Optional[str]:
    """Exact str membership; evil __eq__ never matches a choice."""
    if type(value) is not str:
        return None
    return value if value in choices else None


# --- playwright-check: session/page-check shapes ---
def session_like_or_none(value: Any) -> Any:
    """Injected browser session must carry the session surface.

    Garbage sessions crashed close/navigate raw, and the tool
    dispatch silently fell back to the default session (dropping
    per-Space isolation) for any non-session object.
    """
    if value is None or isinstance(value, (str, bytes, bytearray,
                                           list, tuple, dict, set,
                                           int, float, bool)):
        return None
    try:
        for name in ("navigate", "click", "fill", "state", "close"):
            if not callable(getattr(value, name, None)):
                return None
        getattr(value, "started")
    except Exception:
        return None
    return value


def pages_base_or_none(value: Any) -> Optional[str]:
    """Six-pages check base: loopback http(s) only, no credentials.

    The check fills the smoke password into the base page; an
    arbitrary base (or a credentialed URL) exfiltrated it.
    """
    from urllib.parse import urlparse

    from .loopback import is_loopback_host

    text = url_or_none(value)
    if text is None:
        return None
    try:
        parsed = urlparse(text)
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.username or parsed.password or parsed.fragment:
        return None
    if port is not None and not 1 <= port <= 65535:
        return None
    if not is_loopback_host(parsed.hostname or ""):
        return None
    return text


def pages_password_env_or_none(value: Any) -> Optional[str]:
    """Only the dedicated pages-password env var may be read.

    An arbitrary --password-env name read any secret from the
    environment and filled it into the checked page.
    """
    return value if type(value) is str and value == "JARVIS_PAGES_PASSWORD" else None


def judged_cdp_bind(host: Any, token: Any) -> Optional[str]:
    """Browser-control (CDP/MCP) bind verdict, learned from
    Obscura (h4ckf0r0day/obscura, Apache-2.0; design only, no
    code copied, stealth/proxy behaviour not adopted): loopback
    binds may listen tokenless; any non-loopback bind needs a
    strong bearer token (>=32 bytes, real entropy, no whitespace
    or controls). Garbage hosts/tokens refuse (None) and never
    read as loopback. Hostnames other than loopback names refuse:
    a name can resolve anywhere, so only literal IPs may take
    the token path. Loopback spelling delegates to ``loopback``.
    """
    import ipaddress

    from .loopback import is_loopback_host

    if type(host) is not str or not host.strip() or len(host) > 255:
        return None
    if is_loopback_host(host):
        return "loopback"
    value = host.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return None
    if type(token) is not str or not 32 <= len(token) <= 512:
        return None
    if _has_surrogate(token) or any(
            ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in token):
        return None
    try:
        raw = token.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if len(raw) < 32 or len(set(token)) < 12:
        return None
    return "token"


def cdp_bind_may_listen(host: Any, token: Any) -> bool:
    """True only when ``judged_cdp_bind`` grants a verdict."""
    return judged_cdp_bind(host, token) is not None


def judged_snapshot_ref(ref: Any, ref_generation: Any,
                        current_generation: Any) -> Optional[int]:
    """Snapshot-ref verdict, learned from agent-browser
    (vercel-labs/agent-browser, Apache-2.0; design only, no code
    copied): a ref like ``@e1`` describes the page at snapshot
    time, and after navigation or a DOM change it is stale and
    must be re-snapshotted before acting. Only an exact ``@eN``
    spelling (N >= 1, no leading zero, bounded) whose generation
    exactly equals the current snapshot generation may act;
    stale or garbage refs/generations refuse (None), never act
    on a possibly different element.
    """
    if type(ref_generation) is not int or type(current_generation) is not int:
        return None
    if ref_generation < 0 or current_generation < 0:
        return None
    if ref_generation != current_generation:
        return None
    if type(ref) is not str or not 3 <= len(ref) <= 12:
        return None
    if not ref.startswith("@e"):
        return None
    digits = ref[2:]
    if not digits.isascii() or not digits.isdigit():
        return None
    if digits[0] == "0":
        return None
    return int(digits)


def snapshot_ref_may_act(ref: Any, ref_generation: Any,
                         current_generation: Any) -> bool:
    """True only when ``judged_snapshot_ref`` grants a verdict."""
    return judged_snapshot_ref(
        ref, ref_generation, current_generation) is not None


def judged_secret_fill(scope: Any, url: Any) -> Optional[str]:
    """Domain-scoped secret-fill verdict, learned from Browser Use
    (browser-use/browser-use, MIT; design only, no code copied,
    stealth/CAPTCHA/residential-proxy behaviour not adopted):
    a secret scoped to ``example.com`` types only on that exact
    https host; ``*.example.com`` (optionally ``https://``-prefixed)
    types only on a subdomain, never the apex. Garbage scope/url,
    plain http, userinfo tricks and lookalike hosts refuse (None)
    and never read as a match.
    """
    from urllib.parse import urlsplit

    if type(scope) is not str or type(url) is not str:
        return None
    if _has_surrogate(scope) or _has_surrogate(url):
        return None
    pattern = scope.strip().lower()
    if pattern.startswith("https://"):
        pattern = pattern[len("https://"):]
    pattern = pattern.rstrip("/")
    wildcard = pattern.startswith("*.")
    host_pattern = pattern[2:] if wildcard else pattern
    if not host_pattern or len(host_pattern) > 253:
        return None
    labels = host_pattern.split(".")
    if len(labels) < 2 or any(
            not label or len(label) > 63
            or label.startswith("-") or label.endswith("-")
            or not all(ch.isascii() and (ch.isalnum() or ch == "-")
                       for ch in label)
            for label in labels):
        return None
    try:
        parsed = urlsplit(url.strip())
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme.lower() != "https" or not host:
        return None
    if parsed.username or parsed.password:
        return None
    if port is not None and port != 443:
        return None
    host = host.lower().rstrip(".")
    if wildcard:
        return "wildcard" if host.endswith("." + host_pattern) else None
    return "exact" if host == host_pattern else None


def secret_fill_may_type(scope: Any, url: Any) -> bool:
    """True only when ``judged_secret_fill`` grants a verdict."""
    return judged_secret_fill(scope, url) is not None


_SENSITIVE_HEADERS = frozenset({
    "cookie", "setcookie", "authorization", "proxyauthorization",
    "xapikey", "apikey", "xauthtoken", "authtoken", "xaccesstoken",
    "accesstoken", "xsessiontoken", "sessiontoken", "xcsrftoken",
    "csrftoken", "xpassword", "password",
})


def _fold_header_name(name: str) -> str:
    import unicodedata

    folded = unicodedata.normalize("NFKC", name).lower()
    folded = "".join(ch for ch in folded if ch not in "-_ \t​‌‍﻿")
    return folded.replace("0", "o").replace("1", "i").replace("3", "e")


def judged_network_headers(value: Any) -> Optional[dict]:
    """Network-header redaction verdict, learned from Chrome
    DevTools MCP (ChromeDevTools/chrome-devtools-mcp; Apache-2.0
    to v1.16.0, BSD-3-Clause after the 2026-12-14 move into
    Chromium devtools-frontend; design only, no code copied):
    its network tools hand Cookie/Set-Cookie to the model unless
    redaction is opted in, and default-redaction was declined.
    Jarvis inverts that: sensitive headers (shadow spellings
    folded: case, separators, fullwidth, leet) are redacted by
    default before any model sees them, and garbage structure
    refuses (None) instead of passing through unredacted.
    """
    if type(value) is not dict or len(value) > 500:
        return None
    out = {}
    for name, val in value.items():
        if type(name) is not str or type(val) is not str:
            return None
        if not name or len(name) > 256 or len(val) > 8192:
            return None
        if _has_surrogate(name) or _has_surrogate(val):
            return None
        if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in name):
            return None
        out[name] = ("[redacted]" if _fold_header_name(name)
                     in _SENSITIVE_HEADERS else val)
    return out


def judged_agent_space(actor: Any, space_owner: Any, space_kind: Any,
                       state: Any, human_hold: Any) -> Optional[str]:
    """Agent browser-Space ownership verdict, learned from Ego Lite
    (CitroLabs/ego-lite, MIT; design only, no code copied): each
    agent works in its own isolated browser Space while the human
    keeps browsing in theirs, and the human can take over or stop
    an agent Space at any time. An agent may act only in its own
    assigned agent Space (actor exactly equals space owner, exact
    ``agent`` kind, exact ``running`` state, human hold exactly
    False); the human foreground Space, another agent's Space,
    takeover/stopped states and garbage all refuse (None), never
    read as permission to act.
    """
    if space_kind != "agent" or state != "running":
        return None
    if human_hold is not False:
        return None
    for ident in (actor, space_owner):
        if type(ident) is not str or not 1 <= len(ident) <= 128:
            return None
        if ident != ident.strip() or _has_surrogate(ident):
            return None
        if not all(ch.isascii() and (ch.isalnum() or ch in "-_.")
                   for ch in ident):
            return None
    if actor != space_owner:
        return None
    return actor


def agent_space_may_act(actor: Any, space_owner: Any, space_kind: Any,
                        state: Any, human_hold: Any) -> bool:
    """True only when ``judged_agent_space`` grants a verdict."""
    return judged_agent_space(
        actor, space_owner, space_kind, state, human_hold) is not None


def _origin_parts(value: Any, *, pattern: bool):
    """(scheme, host, port|"*") for an exact http(s) origin, else None."""
    from urllib.parse import urlsplit

    if type(value) is not str or not value or len(value) > MAX_URL_CHARS:
        return None
    if _has_surrogate(value) or any(ord(ch) <= 0x20 for ch in value):
        return None
    wildcard_port = pattern and value.rstrip("/").endswith(":*")
    try:
        parsed = urlsplit(value[:-2] if wildcard_port else value)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not host:
        return None
    if parsed.username or parsed.password:
        return None
    if pattern and (parsed.path not in ("", "/") or parsed.query
                    or parsed.fragment):
        return None
    host = host.lower().rstrip(".")
    if not host:
        return None
    if wildcard_port:
        return scheme, host, "*"
    if port is None:
        port = 443 if scheme == "https" else 80
    return scheme, host, port


def judged_origin_access(url: Any, allowed: Any, blocked: Any):
    """Browser origin allow/block verdict, learned from Playwright
    MCP (microsoft/playwright-mcp, Apache-2.0; design only, no code
    copied): the blocklist is evaluated before the allowlist and a
    pattern may wildcard the port (``http://localhost:*``). Stronger
    than upstream, whose lists are documented as not a security
    boundary: a garbage URL or garbage list entry refuses (None)
    instead of being silently ignored -- a mistyped block entry must
    never read as no block at all. Scheme and port match exactly
    (default ports normalize); userinfo refuses.
    """
    target = _origin_parts(url, pattern=False)
    if target is None:
        return None
    verdicts = []
    for entries in (blocked, allowed):
        if type(entries) not in (list, tuple) or len(entries) > 1000:
            return None
        parsed_entries = []
        for entry in entries:
            parts = _origin_parts(entry, pattern=True)
            if parts is None:
                return None
            parsed_entries.append(parts)
        verdicts.append(parsed_entries)
    blocked_parts, allowed_parts = verdicts

    def matches(parts) -> bool:
        return (parts[0] == target[0] and parts[1] == target[1]
                and (parts[2] == "*" or parts[2] == target[2]))

    if any(matches(parts) for parts in blocked_parts):
        return "block"
    if allowed_parts and not any(matches(parts) for parts in allowed_parts):
        return "block"
    return "allow"


def origin_may_request(url: Any, allowed: Any, blocked: Any) -> bool:
    """True only when ``judged_origin_access`` says allow."""
    return judged_origin_access(url, allowed, blocked) == "allow"


def judged_action_cache(cached_origin: Any, current_url: Any,
                        selector: Any, age_seconds: Any,
                        max_age_seconds: Any) -> Optional[str]:
    """Cached browser-action replay verdict, learned from Stagehand
    (browserbase/stagehand, MIT Copyright (c) 2024 Browserbase Inc.;
    design only, no code copied): act/observe/extract results are
    cached and self-heal when the site changes underneath them.
    A cached selector may replay only on the exact origin it was
    observed on (scheme/host/port, default ports normalize) and
    within its max age; a changed origin or an expired cache reads
    ``heal`` (re-observe, never replay the stale selector), and
    garbage origin/URL/selector/age refuses (None), never replays.
    """
    cached = _origin_parts(cached_origin, pattern=False)
    current = _origin_parts(current_url, pattern=False)
    if cached is None or current is None:
        return None
    if type(selector) is not str or not selector.strip() \
            or len(selector) > MAX_SELECTOR_CHARS \
            or _has_surrogate(selector) \
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in selector):
        return None
    for age in (age_seconds, max_age_seconds):
        if type(age) not in (int, float) or not math.isfinite(age):
            return None
    if age_seconds < 0 or max_age_seconds <= 0:
        return None
    if cached != current or age_seconds > max_age_seconds:
        return "heal"
    return "replay"


def cached_action_may_replay(cached_origin: Any, current_url: Any,
                             selector: Any, age_seconds: Any,
                             max_age_seconds: Any) -> bool:
    """True only when ``judged_action_cache`` says replay."""
    return judged_action_cache(
        cached_origin, current_url, selector,
        age_seconds, max_age_seconds) == "replay"


def judged_element_relocation(candidates: Any, min_similarity: Any,
                              min_margin: Any) -> Optional[str]:
    """Adaptive element relocation verdict, learned from Scrapling
    (D4Vinci/Scrapling, BSD-3-Clause Copyright (c) 2024 Karim
    shoair; design only, no code copied): a saved element
    fingerprint relocates by similarity after the site markup
    changes instead of failing on a dead selector. Stronger than
    upstream's best-match pick: relocation accepts only when the
    best candidate clears ``min_similarity`` AND beats the runner-up
    by ``min_margin`` -- a weak field reads ``lost`` and a near-tie
    reads ``ambiguous`` (re-observe, never guess between lookalikes
    and click the wrong element). Garbage candidates, shadow keys,
    duplicate selectors, or garbage thresholds refuse (None).
    """
    for threshold, low, high in ((min_similarity, 0, 1),
                                 (min_margin, 0, 1)):
        if type(threshold) not in (int, float) \
                or not math.isfinite(threshold):
            return None
        if threshold < low or threshold > high:
            return None
    if min_similarity <= 0 or min_margin >= 1:
        return None
    if type(candidates) not in (list, tuple) \
            or not 1 <= len(candidates) <= 1000:
        return None
    seen = set()
    scores = []
    for entry in candidates:
        if type(entry) is not dict \
                or set(entry) != {"selector", "similarity"}:
            return None
        selector = entry["selector"]
        similarity = entry["similarity"]
        if type(selector) is not str or not selector.strip() \
                or len(selector) > MAX_SELECTOR_CHARS \
                or _has_surrogate(selector) \
                or any(ord(ch) < 32 or ord(ch) == 127
                       for ch in selector):
            return None
        if selector in seen:
            return None
        seen.add(selector)
        if type(similarity) not in (int, float) \
                or not math.isfinite(similarity) \
                or not 0 <= similarity <= 1:
            return None
        scores.append(similarity)
    scores.sort(reverse=True)
    if scores[0] < min_similarity:
        return "lost"
    if len(scores) > 1 and scores[0] - scores[1] < min_margin:
        return "ambiguous"
    return "relocate"


def relocated_element_may_use(candidates: Any, min_similarity: Any,
                              min_margin: Any) -> bool:
    """True only when ``judged_element_relocation`` says relocate."""
    return judged_element_relocation(
        candidates, min_similarity, min_margin) == "relocate"


def _judged_stop_code(value: Any) -> Optional[str]:
    if type(value) is not str or not 1 <= len(value) <= 64:
        return None
    if not value[0].islower() or not all(
            ch.islower() or ch.isdigit() or ch == "_"
            for ch in value):
        return None
    return value


def judged_browser_task_outcome(error_code: Any, stop_codes: Any,
                                validation_state: Any) -> Optional[str]:
    """Browser task outcome verdict, learned from Skyvern
    (Skyvern-AI/skyvern, AGPL-3.0; design only, no code copied):
    a task carries error codes that stop the run in specific
    situations, and a validate step answers page state. Stronger
    than upstream's bool validate: a matched stop code reads
    ``stop`` and wins over any validation result (a login wall
    never validates into success), only exact ``passed`` with no
    stop match reads ``validated``, ``unknown`` reads ``continue``
    (never success), ``failed`` reads ``failed``, and garbage
    codes/states refuse (None) -- a bool never impersonates a
    validation state.
    """
    if validation_state not in ("passed", "failed", "unknown") \
            or type(validation_state) is not str:
        return None
    if type(stop_codes) not in (list, tuple) or len(stop_codes) > 64:
        return None
    stops = set()
    for code in stop_codes:
        judged = _judged_stop_code(code)
        if judged is None or judged in stops:
            return None
        stops.add(judged)
    if error_code is not None:
        judged_error = _judged_stop_code(error_code)
        if judged_error is None:
            return None
        if judged_error in stops:
            return "stop"
    if validation_state == "passed":
        return "validated"
    if validation_state == "failed":
        return "failed"
    return "continue"


def browser_task_may_complete(error_code: Any, stop_codes: Any,
                              validation_state: Any) -> bool:
    """True only when ``judged_browser_task_outcome`` validates."""
    return judged_browser_task_outcome(
        error_code, stop_codes, validation_state) == "validated"


_LIGHT_TASKS = frozenset({
    "extract_text", "extract_dom", "extract_markdown",
    "structured_data", "click", "fill_form",
})
_VISUAL_TASKS = frozenset({
    "screenshot", "visual_qa", "layout_check", "print_pdf",
})


def judged_browser_engine(engine: Any, task: Any,
                          obey_robots: Any,
                          telemetry_off: Any) -> Optional[str]:
    """Headless engine capability verdict, learned from Lightpanda
    (lightpanda-io/browser, AGPL-3.0; design only, no code copied):
    a from-scratch Zig headless browser with no graphical rendering
    pipeline serves extraction/automation far lighter than Chromium,
    and its png/pdf dump is a text-only rendering, not visual truth.
    A lightweight engine may serve non-visual tasks only; visual
    evidence (screenshot/visual QA/layout/print) reads
    ``needs_full`` so a text rendering never fakes a screenshot.
    Stronger than upstream defaults (robots is an opt-in flag and
    telemetry is on by default there): automated fetch reads
    ``refuse`` unless obeying robots and telemetry-off are both
    exact True. Garbage engine/task spelling refuses (None).
    """
    if type(engine) is not str or engine not in ("lightweight", "full"):
        return None
    if type(task) is not str or task not in _LIGHT_TASKS | _VISUAL_TASKS:
        return None
    if obey_robots is not True or telemetry_off is not True:
        return "refuse"
    if engine == "lightweight" and task in _VISUAL_TASKS:
        return "needs_full"
    return "serve"


def browser_engine_may_serve(engine: Any, task: Any,
                             obey_robots: Any,
                             telemetry_off: Any) -> bool:
    """True only when ``judged_browser_engine`` says serve."""
    return judged_browser_engine(
        engine, task, obey_robots, telemetry_off) == "serve"
