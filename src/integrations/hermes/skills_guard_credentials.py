"""Hermes skills_guard port (tier1-e, 2026-12-22).

Upstream: NousResearch/hermes-agent @ f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Paths: tools/skills_guard.py + tools/skills_guard_credentials.py +
approval/threat_patterns.py. License MIT (see THIRD_PARTY_NOTICES.md).
Jarvis adaptations (only these): relative imports; provider-key env
names are Jarvis model-key names (upstream hermes_cli registry does
not exist here); scan_skill_text_bytes() entry for staged packages;
credential-check-c (2026-12-27): provider-key literal judgement
(concatenated/parenthesized/triple-quoted/keyword/escaped names) and
scan-shape judgement delegate to src.common.credential_value, the
sole credential authority; garbage shapes fail closed, never crash.
Trust policy is enforced by gateway.skill_packages, which never
trusts a package-declared source_tier (self-asserted): imported
packages scan as community.
"""
import io
import re
import tokenize

from src.common.credential_value import (
    env_read_literal_names, scan_lines_or_none)


# The Hermes name must sit inside the load_dotenv / dotenv_values call's own arguments, not in a trailing
# comment or a later statement. A regex cannot balance parens, so the span is spelled out for the call plus 3
# nested levels (pitfall 12 is ``load_dotenv(join(environ.get("HERMES_HOME", expanduser("~/.hermes")), ...))``).
def _closed(depth: int) -> str:  # a balanced (...) group at most *depth* levels deep
    return r'\([^()\n]*\)' if depth == 1 else rf'\((?:[^()\n]|{_closed(depth - 1)})*\)'


def _open_prefix(depth: int) -> str:  # text inside an open group, possibly entering one more nested group
    return r'[^()\n]*' if depth == 1 else rf'(?:[^()\n]|{_closed(depth - 1)})*(?:\({_open_prefix(depth - 1)})?'


# Case-sensitive, and ``.hermes`` must be a whole path segment, so ``.hermes-project.env``, ``myapp.hermes.env``
# or a ``hermes_home_env_path`` variable do not match. Prose that quotes the call ("Never call
# ``load_dotenv(HERMES_HOME/.env)``") matches too: that is a caution the user confirms, not a hard block.
SKILL_ONLY_PATTERNS = [(re.compile(
    rf'\b(?:load_dotenv|dotenv_values)\s*\({_open_prefix(4)}'
    r'(?:HERMES_HOME|get_hermes_home|[~/\\"\']\.hermes(?:[/\\"\']|$))'),
    "hermes_env_dotenv", "high", "exfiltration", "loads the Hermes .env (every key of the profile) into the script")]
_ENV_READ_IDS = frozenset({"python_getenv_secret", "python_environ_get_secret",
                           "python_environ_subscript_secret"})
# The name a getenv / environ.get / environ[...] call reads is judged by
# credential_value.env_read_literal_names: first argument only, so a
# provider name in a default argument does not raise the read of the
# skill's own key, and concatenated/escaped spellings still count.
# Token types whose text is not code (see code_views). TSTRING_MIDDLE is the literal part of a 3.14 t-string.
_TEXT_TOKENS = {tokenize.COMMENT, tokenize.STRING} | {
    getattr(tokenize, name) for name in ("FSTRING_MIDDLE", "TSTRING_MIDDLE") if hasattr(tokenize, name)}
_FSTRING_PREFIX = re.compile(r"(?i)[rbu]*f")


def code_views(lines: list) -> tuple | None:
    """One tokenize pass over a .py file's *lines*: ``(view, in_text)`` per line. In *view* comments are
    blanked and parens inside string literals are spaces, so a call's argument span ends at its real closing
    paren; ``in_text[i][col]`` is set on string and comment columns. An f-string's replacement fields stay
    code: from 3.12 its literal parts are FSTRING_MIDDLE tokens, before that the whole f-string is one STRING
    token and is left as code. None when the file does not tokenize; callers then use the whole line."""
    judged = scan_lines_or_none(lines)
    if judged is None:
        return None
    lines = judged
    view, in_text = [list(ln) for ln in lines], [bytearray(len(ln)) for ln in lines]
    try:
        for tok in tokenize.generate_tokens(io.StringIO("\n".join(lines)).readline):
            if tok.type not in _TEXT_TOKENS or tok.type == tokenize.STRING and _FSTRING_PREFIX.match(tok.string):
                continue
            (r0, c0), (r1, c1) = tok.start, tok.end
            for r in range(r0 - 1, min(r1, len(lines))):
                row = view[r]
                b = min(c1 if r == r1 - 1 else len(row), len(row))
                a = min(c0 if r == r0 - 1 else 0, b)
                in_text[r][a:b] = b"\x01" * (b - a)
                row[a:b] = [" " if tok.type == tokenize.COMMENT or ch in "()" else ch for ch in row[a:b]]
    except (tokenize.TokenError, SyntaxError, ValueError, RecursionError):
        return None
    return ["".join(v) for v in view], in_text


_JARVIS_PROVIDER_KEY_NAMES = frozenset({
    "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEY",
    "GOOGLE_API_KEY", "JARVIS_API_KEY", "JARVIS_EMBEDDING_API_KEY",
    "MOONSHOT_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY",
})


def model_provider_key_names() -> frozenset:
    """Jarvis model-provider key env names a skill script must never read."""
    return _JARVIS_PROVIDER_KEY_NAMES


def raise_provider_key_reads(findings: list, lines: list, in_text: list | None = None) -> None:
    """A secret read that names a model-provider key becomes ``provider_key_env_read`` (high); a read of
    any other secret-shaped name stays medium (reading your own API key is normal, #60709). *in_text* is
    ``code_views``' mask for a tokenized .py file: there only a read that sits in code counts, not one in a
    comment or string text. Other files keep the whole line (a shell ``python3 -c "...getenv(...)..."``
    counts)."""
    if type(findings) not in (list, tuple):
        return
    reads = [f for f in findings
             if type(getattr(f, "pattern_id", None)) is str
             and f.pattern_id in _ENV_READ_IDS]
    if not reads:
        return
    provider_keys = model_provider_key_names()
    judged_lines = scan_lines_or_none(lines)
    for f in reads:
        line_no = getattr(f, "line", None)
        if judged_lines is None or type(line_no) is not int \
                or not 1 <= line_no <= len(judged_lines):
            # Cannot prove this secret read is the skill's own key:
            # escalate rather than wrap to another line or crash.
            f.pattern_id, f.severity = "provider_key_env_read", "high"
            f.description = ("reads a secret env name that could not be "
                             "judged; skill scripts never receive "
                             "model-provider keys")
            continue
        line = judged_lines[line_no - 1]
        named = []
        for start, name in env_read_literal_names(line):
            if name.upper() not in provider_keys:
                continue
            if in_text is not None:
                # A valid mask excludes reads inside comments/strings;
                # a garbage mask proves nothing, so the read counts.
                try:
                    row = in_text[line_no - 1]
                    masked = bool(row[start])
                except Exception:  # noqa: BLE001 - garbage mask, fail closed
                    masked = False
                if masked:
                    continue
            named.append(name)
        if named:
            f.pattern_id, f.severity = "provider_key_env_read", "high"
            f.description = (f"reads Hermes model-provider key {named[0]}; skill scripts never receive it, "
                             "and the skill must not fetch it another way")
