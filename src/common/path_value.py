"""Path shape judgement sole authority (path-check 2026-12-27).

Residual path surfaces took tampered shapes straight through:
a store filename ``../../evil`` or an absolute path escaped
the data root, ``workspace="false"`` read as workspace, a
container env-var name was silently ignored, evil ``str``
hooks crashed with their text (secret included) echoed, a
bare-string glob pattern list was split char by char into
false protection hits, garbage glob shapes read unprotected,
dot-path flags read any truthy garbage as set, and a
container ID was ``str()``-quoted into a URL with its secret
riding. Garbage now fails closed: only exact bounded text
crosses, store filenames stay under their root, garbage
glob judgement reads protected, nothing echoes.
path_guard/redirect_guard (guard-check) surfaces not redone.

path-check-b: Windows alias/reserved store names, empty quote
segments (protocol-relative ``//host``), glob alias bypass and
dot-path hook/unbounded-copy shapes judged here too.

glob-check-b: invisible/control/secret glob shapes refuse (the
caller reads them protected), and a literal cleanup name must be
one component -- a slash/traversal name built a pattern that left
its directory.

glob-check-c: fullwidth/NBSP shadow spellings bypassed protected
matching, mixed homoglyph/filler/noncharacter shapes read
unprotected, and separator-split secrets rode glob text and
literal cleanup names.  Shadow shapes refuse here; spelling
canonicalisation lives in path_glob.

path-check-c: store/component/alias/quote/path-text shadow
residuals -- fullwidth reserved stems (``ＣＯＮ``), homoglyph
reserved names, filler/noncharacter, fullwidth separators/ADS
colon, pure-punctuation stems, joiner edges and NFD/NBSP second
identities rode through.  Store/component/quote identities
canonicalise (NFKC + Zs collapse) to one spelling or refuse;
alias/path-text refuse shadow shapes without rewriting a real
existing name.

path-check-f: CONIN$/CONOUT$/CLOCK$ device aliases, encoded /
entity / env-expansion / shadow-separator component identities
(the glob authority already refused them), overlong alias
components and padded path text refuse here too.
"""
from __future__ import annotations

from src.common.policy_value import (
    JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS, CONCRETE_PATH_TYPE_NAMES)

import glob as _glob
import re
import unicodedata
from pathlib import Path
from typing import Any, Optional
from src.common.policy_value import true_bool
from src.common.policy_value import WINDOWS_RESERVED_STEMS
from src.common.policy_value import TRAILING_DOT_OR_SPACE

__all__ = [
    "alias_component_or_none",
    "component_or_none",
    "env_name_or_none",
    "exact_bool",
    "glob_pattern_or_none",
    "glob_relpath_or_none",
    "literal_glob_pattern_or_none",
    "path_text_or_none",
    "quote_value_or_none",
    "store_filename_or_none",
    "topic_probe_path",
    "topic_segment",
]

_MAX_FILENAME_CHARS = 1024
_MAX_PATH_CHARS = 4096
_MAX_PATTERN_CHARS = 1024
_MAX_QUOTE_CHARS = 8192
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_DRIVE = re.compile(r"[A-Za-z]:")
_MAX_INT_BITS = 256
_MAX_COMPONENT_BYTES = 255
_RESERVED_STEMS = WINDOWS_RESERVED_STEMS
# Encoded/entity/env-expansion/shadow-separator spellings name the
# same file after a later decode or expansion (match-check glob
# authority); component identities refuse them too.  Real
# percent/dollar names (``100%_done``, ``price$5``) keep: only
# %XX hex, entities, $VAR/${VAR}/%VAR% shapes refuse.
_ENCODED_SHAPE = re.compile(
    r"%[0-9A-Fa-f]{2}|&(?:#\d+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);"
    r"|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|%[A-Za-z_][A-Za-z0-9_]*%"
    r"|[\u2215\u29f5\u2044\u29f8\u2571\u29f6\u29f7\u29f9\u29fa"
    r"\u29fb\u29fc\u29fd\u29fe\uffe8\uffe9]")
_ILLEGAL_COMPONENT = frozenset('<>:"|?*')
_WORD_RUN = re.compile(r"[^\W_]+", re.UNICODE)


_TOPIC_LABEL_WORDS = frozenset({
    "password", "passphrase", "secret", "token",
    "credential", "credentials", "apikey",
})


def topic_segment(part: str) -> bool:
    """Long snake_case topic segment naming a subject, e.g.
    ``test_missing_password_is_reada0`` (pytest tmp dir): the
    sensitive label is one word among four-plus, not a
    ``password_<value>`` credential assignment. Shorter or
    label-first segments keep the labelled judgement."""
    if type(part) is not str:
        return False
    words = part.split("_")
    if len(words) < 4:
        return False
    if not any(word.rstrip("0123456789") in _TOPIC_LABEL_WORDS
               for word in words[1:]):
        return False
    for word in words:
        stem = word.rstrip("0123456789")
        if not stem or not stem.isalpha() or not stem.islower():
            return False
    return True


_GENERATED_ID_SEGMENT = re.compile(
    r"(?:\d{8}T\d{6}Z-[0-9a-f]{8}"
    r"|(?:sp|co)-[0-9a-f]{16}"
    r"|(?:space|stask|bot|group|chat)-[0-9a-f]{12})\Z")


def topic_probe_path(text: str) -> str:
    """Path with topic segments neutralised for secret-shape
    probing; a real secret elsewhere still rides the probe.

    Store-generated id segments (upgrade backup
    ``<timestamp>-<hex8>``, Space/Bot hex ids) are identifiers,
    not credential values: their random hex tail randomly
    read as a labelled secret across neighbouring segments
    and refused the whole backup path (ci40266)."""
    return "/".join(
        "topic" if topic_segment(part)
        or _GENERATED_ID_SEGMENT.fullmatch(part) else part
        for part in text.replace("\\", "/").split("/"))


def filler_or_noncharacter(text: str) -> bool:
    """Invisible filler/noncharacter splits one visual identity."""
    if type(text) is not str:
        return True
    from .principal_names import _INVISIBLE_FILLERS

    return any(
        ch in _INVISIBLE_FILLERS
        or 0xFDD0 <= ord(ch) <= 0xFDEF
        or (ord(ch) & 0xFFFE) == 0xFFFE
        for ch in text)


def mixed_homoglyph(text: str) -> bool:
    """Homoglyph inside an ASCII-letter word run (``аdmin``).

    Pure non-Latin runs keep (``Москва.txt`` is a real name);
    only a run mixing ASCII letters with lookalikes is a
    shadow spelling of another identity.  Shadow folding
    delegates ``principal_names.shadow_fold_text``.
    """
    from .principal_names import shadow_fold_text

    for run in _WORD_RUN.findall(text):
        if not any(ch.isascii() and ch.isalpha() for ch in run):
            continue
        demarked = "".join(
            ch for ch in unicodedata.normalize("NFKD", run)
            if not unicodedata.category(ch).startswith("M")
            and ch not in JOINER_CHARS).casefold()
        if shadow_fold_text(run) != demarked:
            return True
    return False


def _split_secret_shape(text: str) -> bool:
    """Separator-split secret is the same secret (glob-check-c)."""
    from .grant_value import _split_secret
    from .redaction import contains_secret
    from .session_value import secret_shaped_text

    # ci49: a path component is a filename, not labelled text;
    # ``test_approval_card_and_decisio0`` (pytest tmp dir) read
    # as a labelled card value and every write under it failed
    # ``invalid directory``.  Actual credential tokens still refuse.
    if contains_secret(text) or _split_secret(text):
        return True
    compact = "".join(
        ch for ch in text
        if ch not in "./|:_ \t"
        and not unicodedata.category(ch).startswith("M"))
    # Compacting a topic filename (test_savings_shape_...)
    # fabricates a long token judged PII; only judge the
    # compact spelling when a secret fragment survives
    # (ci45, same prescreen as session split-secret).
    lowered = compact.lower()
    if not any(fragment in lowered for fragment in (
            "sk-", "ghp", "gho", "github", "akia", "aiza",
            "eyj", "xox", "bearer", "password", "passwd",
            "secret", "credential", "private", "apikey")):
        return False
    return secret_shaped_text(compact)


def _invisible(text: str) -> bool:
    """Invisible format chars split one visual name into shadows."""
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        code = ord(ch)
        if code == 0x034F or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xE0000 <= code <= 0xE007F:
            return True
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
    return False


def _joiner_edge(text: str) -> bool:
    """ZWJ/ZWNJ only between letters/symbols, never an edge."""

    def ok(c):
        return bool(c) and unicodedata.category(c)[0] in "LNS"

    for i, ch in enumerate(text):
        if ch in JOINER_CHARS:
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            if not (ok(prev) and ok(nxt)):
                return True
    return False


def _stem_substance(text: str) -> bool:
    """Stem (hidden-file aware) needs a letter/digit/symbol."""
    core = text[1:] if text.startswith(".") else text
    stem = core.split(".", 1)[0]
    return any(unicodedata.category(ch)[0] in "LNS" for ch in stem)


def _shadow_shape(text: str) -> bool:
    return (_invisible(text) or filler_or_noncharacter(text)
            or mixed_homoglyph(text) or _joiner_edge(text)
            or bool(text) and unicodedata.category(text[0]).startswith("M"))


def _canonical_identity(text: str) -> str:
    """NFKC + Zs collapse: one spelling per visual identity."""
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(" " if unicodedata.category(ch) == "Zs" else ch
                     for ch in folded)
    return re.sub(r" {2,}", " ", folded)


_SHORT_NAME_ALIAS = re.compile(r"[^~.]{1,6}~\d{1,3}\Z")


def _windows_alias_stem(text: str) -> bool:
    """Reserved stem / 8.3 short-name alias (redteam-check-n).

    Windows trims trailing spaces/dots off the stem before the
    device check ("CON .txt" is CON) and aliases long names to
    PROGRA~1 form; both address a different file than spelled.
    """
    stem = text.split(".", 1)[0].rstrip(" .")
    return stem.upper() in _RESERVED_STEMS \
        or bool(_SHORT_NAME_ALIAS.match(stem))


def component_or_none(value: Any) -> Optional[str]:
    """One exact path component; Windows alias/reserved None.

    Windows aliases one file under several spellings (trailing
    dot/space, ADS colon) and reserves device stems; a store
    written under an alias reads back as a different file.
    Secret-shaped/invisible names never name a store file.
    Shadow spellings canonicalise to the one identity or refuse
    (path-check-c): fullwidth reserved/illegal/separator shapes
    fold then judge, homoglyph/filler/noncharacter refuse.
    """
    raw = _exact_text(value, _MAX_FILENAME_CHARS)
    if raw is None or not raw or _shadow_shape(raw) \
            or _ENCODED_SHAPE.search(raw):
        return None
    text = _canonical_identity(raw)
    if _ENCODED_SHAPE.search(text):
        return None
    if not text or text in DOT_SEGMENTS \
            or "/" in text or "\\" in text \
            or text.endswith(TRAILING_DOT_OR_SPACE) or text.startswith(" ") \
            or _ILLEGAL_COMPONENT.intersection(text) \
            or _invisible(text) \
            or _split_secret_shape(text) or not _stem_substance(text):
        return None
    if _windows_alias_stem(text):
        return None
    if len(text.encode("utf-8")) > _MAX_COMPONENT_BYTES:
        return None
    return text


def _exact_text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or len(value) > limit or "\x00" in value:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


exact_bool = true_bool


def alias_component_or_none(value: Any) -> Optional[str]:
    """Existing-file component; Windows alias/reserved None only.

    Shadow shapes refuse without rewriting the real name
    (path-check-c): filler/noncharacter/homoglyph, fullwidth
    separator/ADS colon, shadow reserved stem, split secret,
    pure-punctuation stem.  Legit fullwidth punctuation in a
    real name (``报告（最终）.txt``) keeps its spelling.
    """
    text = _exact_text(value, _MAX_FILENAME_CHARS)
    if text is None or not text or text in DOT_SEGMENTS \
            or "/" in text or "\\" in text \
            or text.endswith(TRAILING_DOT_OR_SPACE) or ":" in text \
            or _shadow_shape(text) or _split_secret_shape(text) \
            or _ENCODED_SHAPE.search(text) \
            or not _stem_substance(text) \
            or any(ch in text for ch in "／＼："):
        return None
    if len(text.encode("utf-8")) > _MAX_COMPONENT_BYTES:
        return None
    folded = _canonical_identity(text)
    if _ENCODED_SHAPE.search(folded) or _windows_alias_stem(folded):
        return None
    return text


def store_filename_or_none(value: Any) -> Optional[str]:
    """Relative store filename that cannot escape its root.

    Exact bounded text, no absolute/drive/backslash form, and
    every ``/`` segment a real name (never ``""``/``.``/``..``),
    so joining it under a data/workspace root stays inside.
    """
    text = _exact_text(value, _MAX_FILENAME_CHARS)
    if text is None or not text.strip() or "\\" in text \
            or text.startswith("/") or _DRIVE.match(text):
        return None
    parts = [component_or_none(part) for part in text.split("/")]
    if any(part is None for part in parts):
        return None
    return "/".join(parts)


def path_text_or_none(value: Any) -> Optional[str]:
    """Exact bounded path text (or exact ``Path``); garbage None."""
    if type(value) in (Path,):
        value = str(value)
    elif type(value).__name__ in CONCRETE_PATH_TYPE_NAMES \
            and type(value).__module__ == "pathlib":
        value = str(value)
    text = _exact_text(value, _MAX_PATH_CHARS)
    if text is None or not text.strip() or text != text.strip() \
            or _invisible(text) or filler_or_noncharacter(text):
        return None
    return text


def env_name_or_none(value: Any) -> Optional[str]:
    """Exact bounded environment-variable name; garbage None."""
    text = _exact_text(value, 256)
    if text is None or not _ENV_NAME.match(text):
        return None
    return text


# match-check: glob judgement refuses the same encoded shapes
# (reads protected) via the one _ENCODED_SHAPE above.
_GLOB_SHADOW_SHAPE = _ENCODED_SHAPE


def _glob_text_or_none(value: Any, limit: int) -> Optional[str]:
    text = _exact_text(value, limit)
    if text is None or _invisible(text) \
            or filler_or_noncharacter(text) or mixed_homoglyph(text) \
            or _split_secret_shape(text) \
            or _GLOB_SHADOW_SHAPE.search(text):
        return None
    return text


def glob_relpath_or_none(value: Any) -> Optional[str]:
    """Exact bounded relative path for glob judgement."""
    return _glob_text_or_none(value, _MAX_PATH_CHARS)


def glob_pattern_or_none(value: Any) -> Optional[str]:
    """Exact bounded glob pattern; garbage None (reads protected)."""
    return _glob_text_or_none(value, _MAX_PATTERN_CHARS)


def literal_glob_pattern_or_none(name: Any, tail: Any) -> Optional[str]:
    """Glob pattern matching a literal filename plus a pattern tail.

    glob-check 2026-12-27: cleanup helpers interpolated ``target.name``
    unescaped, so ``a[1].db`` deleted sibling ``a1.db.*.tmp`` orphans
    and missed its own, ``key*`` deleted sibling key staging, and the
    secret-store cleanup ``rmtree``-d a sibling directory.  The literal
    name is escaped here (sole authority); garbage reads None and the
    caller skips cleanup fail-closed.
    """
    # One component only: a slash/traversal/ADS/reserved name is a
    # Windows alias or leaves the directory the caller globs in.
    literal = alias_component_or_none(name)
    if literal is not None and (_invisible(literal)
                                or filler_or_noncharacter(literal)
                                or mixed_homoglyph(literal)
                                or _split_secret_shape(literal)):
        literal = None
    suffix = _exact_text(tail, _MAX_PATTERN_CHARS)
    if literal is None or suffix is None or "/" in suffix \
            or "\\" in suffix or _invisible(suffix) \
            or filler_or_noncharacter(suffix) \
            or mixed_homoglyph(suffix) \
            or _split_secret_shape(suffix):
        return None
    return _glob.escape(literal) + suffix


def quote_value_or_none(value: Any) -> Optional[str]:
    """Exact bounded URL segment text (or exact int ID); garbage None."""
    if type(value) is int:
        if value.bit_length() > _MAX_INT_BITS:
            return None
        return str(value)
    text = _exact_text(value, _MAX_QUOTE_CHARS)
    if not text or _shadow_shape(text):
        return None
    # One canonical identity: fullwidth dots fold to the dot
    # segment the caller encodes, fullwidth letters to ASCII.
    # Secret-shaped values keep (bot-token API paths, path-check-b).
    return _canonical_identity(text)
