"""Schema shape judgement sole authority (schema-check 20261226).

Pipeline schema/validator definitions and schema-guided argument
repair read caller/model shapes.  A wrong shape reading is fail-open
in the worst places: an unknown schema type passed anything, ``True``
passed ``int``, NaN passed every min/max, a bare-string enum
substring-matched, a bad pattern only warned, and ``"false"`` flags
bool()-read as on.  This module only judges shapes, fail-closed,
delegating label/flag judgement to ``catalog_value``/``policy_value``:
containers are never str()-ified, a bare string is one entry,
exact types only and secret-shaped text never rides, and
garbage definitions are refused at construction, never at record
time.  Validation policy (what counts as an error) stays with the
validators.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from .catalog_value import label_or_none, shadow_known_key, squashed_key
from .policy_value import strict_bool, DOT_SEGMENTS, HTTP_SCHEME_PREFIXES
from .session_value import secret_shaped_text
from .policy_value import UNSAFE_TEXT_CATEGORIES as _UNSAFE_CATEGORIES
from src.common.policy_value import SECRET_PREFIX_SEGMENTS
from src.common.policy_value import MAGIC_LINK_PAIR

MAX_FIELDS = 256
MAX_FIELD = 200
MAX_PATTERN = 2000
MAX_ENUM = 256
MAX_LENGTH_BOUND = 10_000_000
MAX_ENUM_TEXT = 10_000
MAX_JSON_SCHEMA_STRING = 65_536
MAX_JSON_SCHEMA_CHARS = 1_000_000


def _unsafe_text(text: str) -> bool:
    """Secret-shaped / bidi / surrogate / control text never rides.

    Split/encoded secret judgement delegates to the distill
    authority (schema-check-d: ``s,k-...`` / ``&#115;k-...`` /
    ``%73k-...`` rode const/enum/pattern/operationId past the
    plain session scan, and const/enum echoes it in errors).
    Long schema prose scans in overlapping windows so a 64KiB
    description never burns the split-join scan whole.
    """
    if secret_shaped_text(text) or any(
            unicodedata.category(ch) in _UNSAFE_CATEGORIES
            for ch in text):
        return True
    from .distill_value import secret_shaped

    if len(text) <= 8192:
        return secret_shaped(text)
    step = 8192 - 512
    return any(secret_shaped(text[start:start + 8192])
               for start in range(0, len(text), step))


def _label_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    label = label_or_none(value, MAX_FIELD)
    return label if label is not None and not _unsafe_text(label) else None


TYPE_MAP: Dict[str, Any] = {
    "str": str, "string": str, "int": int, "integer": int,
    "float": float, "number": (int, float), "bool": bool,
    "boolean": bool, "list": list, "dict": dict, "object": dict,
}
_RULE_KEYS = {"type", "required", "pattern", "min_length",
              "max_length", "min", "max", "enum"}


def flag_or_none(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, None takes default, ``"false"`` is garbage."""
    if type(default) is not bool:
        return None
    return strict_bool(value, default)


def field_entries_or_none(value: Any) -> Optional[List[str]]:
    """Field names: a bare string is one field, never its characters."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or not value \
            or len(value) > MAX_FIELDS:
        return None
    out: List[str] = []
    for item in value:
        label = _label_or_none(item)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (never bool/str/NaN/Inf/huge int), else None."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        return None
    out = float(value)
    # -0.0 reads canonical 0.0 in every judged copy.
    return out + 0.0 if math.isfinite(out) else None


def range_pair_or_none(value: Any) -> Optional[Tuple[Optional[float],
                                                     Optional[float]]]:
    """(min, max) pair of finite-or-None bounds with min <= max."""
    if type(value) not in (list, tuple) or len(value) != 2:
        return None
    lo = None if value[0] is None else finite_or_none(value[0])
    hi = None if value[1] is None else finite_or_none(value[1])
    if (value[0] is not None and lo is None) \
            or (value[1] is not None and hi is None):
        return None
    if lo is not None and hi is not None and lo > hi:
        return None
    return (lo, hi)


def _strip_group_prefix(body: str):
    """(body, case_insensitive) with group prefix removed.

    ``(?:...)`` was the only prefix the alternation scan stripped, so
    named ``(?P<n>a|aa)+`` and flag ``(?i:a|aa)+`` groups hid their
    branches behind the prefix and passed.  ``ci`` is True/False when
    the prefix sets/clears ``i``, else None (inherit).
    """
    if body.startswith("?:"):
        return body[2:], None
    m = re.match(r"\?P<[^>]+>", body)
    if m:
        return body[m.end():], None
    m = re.match(r"\?([aiLmsux]*)(?:-([aiLmsux]*))?:", body)
    if m:
        on, off = m.group(1), m.group(2) or ""
        ci = True if "i" in on else False if "i" in off else None
        return body[m.end():], ci
    if body.startswith(("?=", "?!", "?<=", "?<!")):
        return body[3:] if body[2] in "=!" else body[2:], None
    m = re.match(r"\?\([^)]*\)", body)
    if m:  # conditional (?(id)yes|no)
        return body[m.end():], None
    if body.startswith("?#"):
        return "", None
    return body, None


def _escape_atom(text: str, i: int):
    """(kind, value, next) for an escape at ``i`` (backslash).

    kind is ``lit`` (decoded char), ``class`` (w/d/s family),
    ``zero`` (zero-width assertion) or ``dot`` (backreference /
    undecodable: content unknown, overlaps everything).  Judging
    ``\\x61`` as the literal ``x`` let ``(\\x61|aa)+`` and
    ``([\\x61]|a)+`` pass as disjoint from ``a`` while matching
    ``a`` exactly, so every literal spelling (hex, unicode, octal,
    named, control) decodes to the char it matches.
    """
    esc = text[i + 1]
    if esc in "wdsWDS":
        return "class", esc, i + 2
    if esc in "bBAZ":
        return "zero", esc, i + 2
    control = {"a": "\a", "f": "\f", "n": "\n", "r": "\r",
               "t": "\t", "v": "\v"}
    if esc in control:
        return "lit", control[esc], i + 2
    if esc in "xuU":
        width = {"x": 2, "u": 4, "U": 8}[esc]
        digits = text[i + 2:i + 2 + width]
        if len(digits) == width and all(
                c in "0123456789abcdefABCDEF" for c in digits) \
                and int(digits, 16) <= 0x10FFFF:
            return "lit", chr(int(digits, 16)), i + 2 + width
        return "dot", "", i + 2
    if esc == "N" and text[i + 2:i + 3] == "{":
        end = text.find("}", i + 3)
        if end > 0:
            try:
                return "lit", unicodedata.lookup(text[i + 3:end]), end + 1
            except (KeyError, ValueError):
                pass
        return "dot", "", i + 2
    if esc == "g" and text[i + 2:i + 3] == "<":
        end = text.find(">", i + 3)
        return "dot", "", end + 1 if end > 0 else i + 2
    if esc.isdigit():
        octal = re.match(r"[0-3][0-7][0-7]|0[0-7]{0,2}", text[i + 1:])
        if octal and (len(octal.group(0)) == 3 or esc == "0"):
            return "lit", chr(int(octal.group(0), 8)), \
                i + 1 + len(octal.group(0))
        return "dot", "", i + 2  # backreference: unknown content
    return "lit", esc, i + 2


def _strip_verbose(text: str) -> str:
    """Pattern with verbose-mode whitespace/comments removed.

    ``(?x)(a |aa)+`` judged branch ``a `` disjoint from ``aa``
    though verbose mode makes it ``a``.  Whitespace and ``#``
    comments are dropped only where the ``x`` flag is in scope
    (global or ``(?x:...)`` / ``(?-x:...)``), never inside a
    character class or after a backslash, where they are literal.
    """
    out, stack, i = [], [False], 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            out.append(text[i:i + 2])
            i += 2
            continue
        if ch == "[":
            j = i + 1
            if j < len(text) and text[j] == "^":
                j += 1
            if j < len(text) and text[j] == "]":
                j += 1
            while j < len(text) and text[j] != "]":
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
            continue
        if ch == "(":
            comment = re.match(r"\(\#[^)]*\)", text[i:])
            if comment:
                out.append(comment.group(0))
                i += comment.end()
                continue
            flag_only = re.match(
                r"\(\?([aiLmsux]+)(?:-([aiLmsux]*))?\)", text[i:])
            if flag_only:
                if "x" in flag_only.group(1):
                    stack[-1] = True
                elif "x" in (flag_only.group(2) or ""):
                    stack[-1] = False
                out.append(flag_only.group(0))
                i += flag_only.end()
                continue
            scoped = re.match(
                r"\(\?([aiLmsux]*)(?:-([aiLmsux]*))?:", text[i:])
            if scoped:
                if "x" in scoped.group(1):
                    stack.append(True)
                elif "x" in (scoped.group(2) or ""):
                    stack.append(False)
                else:
                    stack.append(stack[-1])
                out.append(scoped.group(0))
                i += scoped.end()
                continue
            stack.append(stack[-1])
            out.append(ch)
            i += 1
            continue
        if ch == ")" and len(stack) > 1:
            stack.pop()
            out.append(ch)
            i += 1
            continue
        if stack[-1] and ch in " \t\n\r\f\v":
            i += 1
            continue
        if stack[-1] and ch == "#":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _branch_first_atom(branch: str):
    """First-atom descriptor + can-match-empty for one alternation branch."""
    atoms = []
    i = 0
    while i < len(branch):
        ch = branch[i]
        if ch in "^$":
            i += 1
            continue
        if ch == "(":
            # Group atom: descriptor unknown (conservative dot), unless the
            # group is a plain literal/alternation we can see through.
            depth = 1
            j = i + 1
            while j < len(branch) and depth:
                if branch[j] == "\\":
                    j += 1
                elif branch[j] == "(":
                    depth += 1
                elif branch[j] == ")":
                    depth -= 1
                j += 1
            inner = _strip_group_prefix(branch[i + 1:j - 1])[0]
            sub = [_branch_first_atom(b) for b in _split_branches(inner)] \
                if "|" in inner else [_branch_first_atom(inner)]
            desc = ("group", tuple(d for d, _, _ in sub))
            empty = any(e for _, e, _ in sub)
            i = j
        elif ch == "[":
            j = i + 1
            if j < len(branch) and branch[j] == "^":
                j += 1
            if j < len(branch) and branch[j] == "]":
                j += 1
            while j < len(branch) and branch[j] != "]":
                j += 2 if branch[j] == "\\" else 1
            desc = ("class", branch[i:j + 1])
            empty = False
            i = j + 1
        elif ch == "\\" and i + 1 < len(branch):
            kind, value, i = _escape_atom(branch, i)
            if kind == "zero":
                continue
            desc = ("esc", value) if kind == "class" else \
                ("dot", "") if kind == "dot" else ("lit", value)
            empty = False
        elif ch == ".":
            desc = ("dot", "")
            empty = False
            i += 1
        else:
            desc = ("lit", ch)
            empty = False
            i += 1
        # Optional quantifier on this atom?
        optional = empty
        if i < len(branch) and branch[i] in "?*":
            optional = True
            i += 1
            if i < len(branch) and branch[i] == "?":
                i += 1
        elif i < len(branch) and branch[i] == "{":
            m = re.match(r"\{(\d+)(?:,(\d*))?\}", branch[i:])
            if m:
                if int(m.group(1)) == 0:
                    optional = True
                i += len(m.group(0))
                if i < len(branch) and branch[i] == "?":
                    i += 1
        elif i < len(branch) and branch[i] == "+":
            i += 1
            if i < len(branch) and branch[i] == "?":
                i += 1
        atoms.append((desc, optional))
    if not atoms:
        return ("empty", ""), True, ""
    literal = "".join(d[1] for d, _ in atoms) \
        if all(d[0] == "lit" and not opt for d, opt in atoms) else None
    return atoms[0][0], all(opt for _, opt in atoms), literal


def _split_branches(body: str):
    """Split a group body on top-level alternation bars."""
    parts, depth, start, i = [], 0, 0, 0
    while i < len(body):
        ch = body[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            i += 1
            if i < len(body) and body[i] == "^":
                i += 1
            if i < len(body) and body[i] == "]":
                i += 1
            while i < len(body) and body[i] != "]":
                i += 2 if body[i] == "\\" else 1
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "|" and depth == 0:
            parts.append(body[start:i])
            start = i + 1
        i += 1
    parts.append(body[start:])
    return parts


def _class_chars(cls: str):
    """(chars, negated) for a [...] descriptor; ranges capped.

    Escape spellings decode (``[\\x61]`` holds ``a``, not
    ``x``/``6``/``1``); an escaped ``-`` is a literal, never a
    range dash.
    """
    inner = cls[1:-1]
    negated = inner.startswith("^")
    if negated:
        inner = inner[1:]
    tokens = []  # (char or None for class escape, was_escaped)
    i = 0
    while i < len(inner):
        if inner[i] == "\\" and i + 1 < len(inner):
            if inner[i + 1] == "b":  # backspace inside a class
                tokens.append(("\x08", True))
                i += 2
                continue
            kind, value, i = _escape_atom(inner, i)
            tokens.append((value if kind == "lit" else None, True))
            continue
        tokens.append((inner[i], False))
        i += 1
    chars = set()
    i = 0
    while i < len(tokens):
        char = tokens[i][0]
        if char is None:
            return None, negated
        if i + 2 < len(tokens) and tokens[i + 1] == ("-", False):
            hi_char = tokens[i + 2][0]
            if hi_char is None:
                return None, negated
            lo, hi = ord(char), ord(hi_char)
            if hi < lo or hi - lo > 512:
                return None, negated
            chars.update(chr(c) for c in range(lo, hi + 1))
            i += 3
            continue
        chars.add(char)
        i += 1
    return chars, negated


def _esc_has(esc: str, ch: str) -> bool:
    if esc == "w":
        return ch.isalnum() or ch == "_"
    if esc == "d":
        return ch.isdigit()
    if esc == "s":
        return ch.isspace()
    if esc == "W":
        return not (ch.isalnum() or ch == "_")
    if esc == "D":
        return not ch.isdigit()
    return not ch.isspace()


def _atoms_overlap(a, b) -> bool:
    if a[0] == "empty" or b[0] == "empty":
        return True
    if a[0] == "group":
        return any(_atoms_overlap(x, b) for x in a[1])
    if b[0] == "group":
        return any(_atoms_overlap(a, x) for x in b[1])
    if a[0] == "dot" or b[0] == "dot":
        return True
    if a[0] == "lit" and b[0] == "lit":
        return a[1] == b[1]
    if a[0] == "lit" and b[0] == "esc":
        return _esc_has(b[1], a[1])
    if a[0] == "esc" and b[0] == "lit":
        return _esc_has(a[1], b[1])
    if a[0] == "esc" and b[0] == "esc":
        disjoint = {frozenset(p) for p in
                    (("w", "s"), ("d", "s"), ("W", "w"), ("D", "d"),
                     ("S", "s"))}
        return frozenset((a[1], b[1])) not in disjoint
    # class involved
    if a[0] == "class" and b[0] == "class":
        ca, na = _class_chars(a[1])
        cb, nb = _class_chars(b[1])
        if ca is None or cb is None or na or nb:
            return True
        return bool(ca & cb)
    cls, other = (a, b) if a[0] == "class" else (b, a)
    chars, negated = _class_chars(cls[1])
    if chars is None or negated:
        return True
    if other[0] == "lit":
        return other[1] in chars
    return any(_esc_has(other[1], c) for c in chars)


def _branches_overlap(a, b) -> bool:
    """Plain-literal branches only hazard when one is a prefix of the
    other (``(bar|baz)+`` partitions deterministically and keeps);
    anything else falls back to first-atom overlap."""
    if a[2] is not None and b[2] is not None:
        return a[2].startswith(b[2]) or b[2].startswith(a[2])
    return _atoms_overlap(a[0], b[0])


def _fold_desc(desc):
    if desc[0] == "lit":
        return ("lit", desc[1].casefold())
    if desc[0] == "group":
        return ("group", tuple(_fold_desc(d) for d in desc[1]))
    if desc[0] == "class" and "\\" not in desc[1]:
        return ("class", desc[1].lower())
    return desc


def _alternation_hazard(text: str) -> bool:
    """Quantified group whose alternation branches can match the same
    prefix (``(a|aa)+``, ``([a-c]|b)+``) or match empty beside a real
    branch (``(a|a?)+``) backtracks exponentially even though no inner
    unbounded quantifier exists.  Disjoint branches (``(cat|dog)+``)
    keep.  Hazard propagates out through wrapping groups, so
    ``((a|aa))+$`` is caught too."""
    # stack frames: [body_start, child_hazard, case_insensitive]
    stack = []
    global_ci = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            i += 1
            if i < len(text) and text[i] == "^":
                i += 1
            if i < len(text) and text[i] == "]":
                i += 1
            while i < len(text) and text[i] != "]":
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if ch == "(":
            flag_only = re.match(
                r"\(\?([aiLmsux]+)(?:-([aiLmsux]*))?\)", text[i:])
            if flag_only:  # (?i) applies to the rest of the pattern
                if "i" in flag_only.group(1):
                    global_ci = True
                elif "i" in (flag_only.group(2) or ""):
                    global_ci = False
                i += flag_only.end()
                continue
            prefix = re.match(
                r"\(\?([aiLmsux]*)(?:-([aiLmsux]*))?:", text[i:])
            if prefix and ("i" in prefix.group(1)
                           or "i" in (prefix.group(2) or "")):
                ci = "i" in prefix.group(1)
            else:
                ci = global_ci
            stack.append([i + 1, False, ci])
            i += 1
            continue
        if ch == ")" and stack:
            start, child_hazard, ci = stack.pop()
            body = _strip_group_prefix(text[start:i])[0]
            branches = _split_branches(body)
            own = False
            if len(branches) > 1:
                judged = [_branch_first_atom(b) for b in branches]
                if ci:  # (?i)(a|A)+ branches overlap after folding
                    judged = [(_fold_desc(d), e,
                               lit.casefold() if lit else lit)
                              for d, e, lit in judged]
                own = any(empty for _, empty, _ in judged) or any(
                    _branches_overlap(judged[x], judged[y])
                    for x in range(len(judged))
                    for y in range(x + 1, len(judged)))
            hazard = own or child_hazard
            rest = text[i + 1:]
            brace = re.match(r"\{([0-9]+)(?:,([0-9]*))?\}", rest)
            quantified = rest.startswith(("+", "*")) or (
                brace is not None and (
                    brace.group(2) == "" and "," in brace.group(0)
                    or int(brace.group(2) or brace.group(1)) > 1))
            if hazard and quantified:
                return True
            if stack and hazard:
                stack[-1][1] = True
            i += 1
            continue
        i += 1
    return False


def _adjacent_unbounded_hazard(text: str) -> bool:
    """Adjacent overlapping quantified atoms hang with no group:
    five variable atoms ``a*a*a*a*a*b`` partition polynomially and
    22+ optional atoms ``a?a?a?...b`` partition into 2**22 ways
    though each atom matches at most once.  Runs break on any
    other atom; an optional atom inside a variable run continues
    it without counting as variable.
    """
    run_desc, variable_run, optional_run = None, 0, 0

    def feed(desc, kind):
        nonlocal run_desc, variable_run, optional_run
        if kind is None:
            run_desc, variable_run, optional_run = None, 0, 0
            return False
        if run_desc is not None and _atoms_overlap(run_desc, desc):
            if kind == "variable":
                variable_run += 1
            else:
                optional_run += 1
        else:
            run_desc = desc
            variable_run = 1 if kind == "variable" else 0
            optional_run = 1 if kind == "optional" else 0
        return variable_run >= 5 or optional_run >= 22

    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth, j = 1, i + 1
            while j < len(text) and depth:
                if text[j] == "\\":
                    j += 1
                elif text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            inner = _strip_group_prefix(text[i + 1:j - 1])[0]
            desc = _single_variable_atom(inner)
            kind = "variable" if desc is not None else None
            if desc is None:
                desc = _single_optional_atom(inner)
                kind = "optional" if desc is not None else None
            outer, i = _quantifier_kind(text, j)
            if desc is None and outer is not None:
                # (ab)*(ab)*... / (ab)?(ab)?... the quantified
                # group itself is the adjacent atom.
                desc, kind = _branch_first_atom(inner)[0], outer
            if feed(desc, kind):
                return True
            continue
        elif ch == "[":
            j = i + 1
            if j < len(text) and text[j] == "^":
                j += 1
            if j < len(text) and text[j] == "]":
                j += 1
            while j < len(text) and text[j] != "]":
                j += 2 if text[j] == "\\" else 1
            desc, i = ("class", text[i:j + 1]), j + 1
        elif ch == "\\" and i + 1 < len(text):
            kind, value, i = _escape_atom(text, i)
            if kind == "zero":
                continue
            desc = ("esc", value) if kind == "class" else \
                ("dot", "") if kind == "dot" else ("lit", value)
        elif ch == ".":
            desc, i = ("dot", ""), i + 1
        elif ch in "^$|":
            run_desc, variable_run, optional_run = None, 0, 0
            i += 1
            continue
        else:
            desc, i = ("lit", ch), i + 1
        kind, i = _quantifier_kind(text, i)
        if feed(desc, kind):
            return True
    return False


def _single_atom(body: str):
    """(descriptor, rest) when a group body starts with one plain
    atom (literal / class / escape / dot), else (None, body)."""
    if not body:
        return None, body
    if body[0] == "[":
        j = body.find("]")
        if j < 0:
            return None, body
        return ("class", body[:j + 1]), body[j + 1:]
    if body[0] == "\\" and len(body) > 1:
        kind, value, end = _escape_atom(body, 0)
        if kind == "zero":
            return None, body
        desc = ("esc", value) if kind == "class" else \
            ("dot", "") if kind == "dot" else ("lit", value)
        return desc, body[end:]
    if body[0] == ".":
        return ("dot", ""), body[1:]
    if body[0] in "()+*?{}|^$":
        return None, body
    return ("lit", body[0]), body[1:]


def _single_variable_atom(body: str):
    """Descriptor when a group body is one variable-quantified atom
    (``(a+)``, ``(?:\\w*)``), else None."""
    desc, rest = _single_atom(body)
    if desc is None:
        return None
    kind, end = _quantifier_kind(rest, 0)
    return desc if kind == "variable" and end == len(rest) else None


def _single_optional_atom(body: str):
    """Descriptor when a group body is one optional atom
    (``(a?)``, ``(?:\\w{0,1})``), else None."""
    desc, rest = _single_atom(body)
    if desc is None:
        return None
    kind, end = _quantifier_kind(rest, 0)
    return desc if kind == "optional" and end == len(rest) else None


def _quantifier_kind(text: str, i: int):
    """(kind, next_index) for a quantifier at ``i``: ``variable``
    for ``+``/``*``/``{n,}``/bounded ranges with width
    (``{1,3}``), ``optional`` for ``?``/``{0,1}`` (matches at
    most once, but 22+ in a row partition exponentially), else
    None with the quantifier still consumed (exact ``{3}``
    partitions deterministically and keeps)."""
    if i >= len(text):
        return None, i
    if text[i] == "?":
        j = i + 1
        if j < len(text) and text[j] in "?+":
            j += 1
        return "optional", j
    if text[i] in "+*":
        j = i + 1
        if j < len(text) and text[j] in "?+":
            j += 1
        return "variable", j
    if text[i] == "{":
        m = re.match(r"\{(\d*)(?:,(\d*))?\}", text[i:])
        if m and (m.group(1) or m.group(2) is not None):
            lo = int(m.group(1)) if m.group(1) else 0
            hi = None if m.group(2) == "" else \
                int(m.group(2)) if m.group(2) else lo
            j = i + m.end()
            if j < len(text) and text[j] in "?+":
                j += 1
            if hi is None or (hi > lo and hi >= 2):
                return "variable", j
            if lo == 0 and hi == 1:
                return "optional", j
            return None, j
    return None, i


def _variable_quantifier(text: str, i: int):
    kind, j = _quantifier_kind(text, i)
    return kind == "variable", j


def catastrophic_pattern(text: str) -> bool:
    """Nested unbounded quantifier (``(a+)+``) hangs the validator.

    A quantified group whose body itself carries an unbounded
    quantifier backtracks exponentially on a near-miss string
    (schema-check-e); bounded groups and plain alternation keep.
    """
    text = _strip_verbose(text)
    stack: List[bool] = []
    closed: Optional[bool] = None
    index = 0
    while index < len(text):
        ch = text[index]
        if ch == "\\":
            index += 2
            closed = None
            continue
        if ch == "[":
            index += 1
            if index < len(text) and text[index] == "^":
                index += 1
            if index < len(text) and text[index] == "]":
                index += 1
            while index < len(text) and text[index] != "]":
                index += 2 if text[index] == "\\" else 1
            index += 1
            closed = None
            continue
        if ch == "(":
            stack.append(False)
            closed = None
            index += 1
            continue
        if ch == ")":
            closed = stack.pop() if stack else False
            if closed and stack:
                stack[-1] = True
            index += 1
            continue
        unbounded = ch in "+*"
        if ch == "{":
            match = re.match(r"\{(\d*)(?:,(\d*))?\}", text[index:])
            if match and (match.group(1)
                          or match.group(2) is not None):
                lo = int(match.group(1)) if match.group(1) else 0
                hi = None if match.group(2) == "" else \
                    int(match.group(2)) if match.group(2) else lo
                # (a{1,3})+ partitions exponentially though every
                # quantifier is bounded; (a+){10} likewise.  Exact
                # {3} inner / {2} outer keep (deterministic/quadratic).
                unbounded = hi is None or (hi > lo and hi >= 2)
                if closed and (unbounded or (hi or 0) >= 3):
                    return True
                index += len(match.group(0)) - 1
        if unbounded:
            if closed:
                return True
            if stack:
                stack[-1] = True
        if ch not in "+*?":
            closed = None
        index += 1
    return _alternation_hazard(text) \
        or _adjacent_unbounded_hazard(text)


def pattern_or_none(value: Any):
    """Compiled pattern from a bounded string / compiled pattern."""
    if type(value) is re.Pattern:
        pat = value.pattern
        return value if type(pat) is str and pat \
            and len(pat) <= MAX_PATTERN and not _unsafe_text(pat) \
            and not catastrophic_pattern(pat) else None
    if type(value) is not str or not value \
            or len(value) > MAX_PATTERN or _unsafe_text(value) \
            or catastrophic_pattern(value):
        return None
    try:
        return re.compile(value)
    except re.error:
        return None


def type_spec_or_none(value: Any):
    """A type or tuple of types (bool is not int), else None.

    Only exact-metaclass types: an evil metaclass ``__instancecheck__``
    must never forge a match, and an evil tuple ``__contains__`` must
    never forge bool membership.
    """
    if type(value) is type:
        return value
    if type(value) is tuple and value and len(value) <= 16 \
            and all(type(t) is type for t in value):
        return value
    return None


def value_matches_type(value: Any, expected: Any) -> bool:
    """isinstance with bool never counting as int/float/number."""
    judged = type_spec_or_none(expected)
    if judged is None:
        return False
    if type(value) is bool and judged is not bool \
            and not (type(judged) is tuple
                     and any(t is bool for t in judged)):
        return False
    return isinstance(value, judged)


def enum_contains(enum_values: List[Any], value: Any) -> bool:
    """Strict-type membership: True is not 1, "min" is not in "admin".

    Exact containers/scalars only, so an evil ``__eq__``/iteration
    hook can never forge membership.
    """
    if type(enum_values) not in (list, tuple) \
            or len(enum_values) > MAX_ENUM:
        return False
    if value is not None and type(value) not in (str, int, float, bool):
        return False
    for item in enum_values:
        if item is not None and type(item) not in (str, int, float, bool):
            continue
        if type(item) is type(value) and item == value:
            return True
        if type(item) in (int, float) and type(value) in (int, float) \
                and item == value:
            return True
    return False


def unique_key(value: Any, _depth: int = 0, _budget: Any = None):
    """Hashable strict-type key for any JSON-like value (1 != True).

    Exact types only: evil subclass iteration/eq/repr hooks never
    run, huge text/ints are digested instead of copied into the key,
    and containers share one node budget (over-budget/deep/other
    values key by identity, never a false duplicate).
    """
    if type(_depth) is not int:
        _depth = 9
    if type(_budget) is not list or not _budget \
            or type(_budget[0]) is not int:
        _budget = [10_000]
    _budget[0] -= 1
    if _budget[0] < 0 or _depth > 8:
        return ("object", id(value))
    if value is None or type(value) is bool:
        return (type(value).__name__, value)
    if type(value) is int:
        if value.bit_length() <= 256:
            return ("int", value)
        raw = value.to_bytes((value.bit_length() + 8) // 8, "little",
                             signed=True)
        return ("int-sha256", hashlib.sha256(raw).hexdigest())
    if type(value) is float:
        return ("float", value if math.isfinite(value) else str(value))
    if type(value) is str:
        if len(value) <= 1000:
            return ("str", value)
        digest = hashlib.sha256(
            value.encode("utf-8", "surrogatepass")).hexdigest()
        return ("str-sha256", len(value), digest)
    if type(value) in (list, tuple):
        return ("seq", tuple(
            unique_key(v, _depth + 1, _budget) for v in value))
    if type(value) is dict:
        return ("map", tuple(sorted(
            ((unique_key(k, _depth + 1, _budget),
              unique_key(v, _depth + 1, _budget))
             for k, v in value.items()), key=repr)))
    if type(value) in (set, frozenset):
        return ("set", tuple(sorted(
            (unique_key(v, _depth + 1, _budget) for v in value),
            key=repr)))
    return ("object", id(value))


def _rule_or_none(rules: Any) -> Optional[Dict[str, Any]]:
    if type(rules) is not dict \
            or any(type(k) is not str for k in rules) \
            or set(rules) - _RULE_KEYS:
        return None
    out: Dict[str, Any] = {}
    if "type" in rules:
        name = rules["type"]
        if type(name) is not str or len(name) > 64 \
                or name.strip().lower() not in TYPE_MAP:
            return None
        out["type"] = name.strip().lower()
    if "required" in rules:
        required = flag_or_none(rules["required"], False)
        if required is None:
            return None
        out["required"] = required
    for key in ("min_length", "max_length"):
        if key in rules:
            bound = rules[key]
            if type(bound) is not int or not 0 <= bound <= MAX_LENGTH_BOUND:
                return None
            out[key] = bound
    if out.get("min_length", 0) > out.get("max_length", 1 << 62):
        return None
    for key in ("min", "max"):
        if key in rules:
            bound = finite_or_none(rules[key])
            if bound is None:
                return None
            out[key] = bound
    if "min" in out and "max" in out and out["min"] > out["max"]:
        return None
    if "pattern" in rules:
        pattern = pattern_or_none(rules["pattern"])
        if pattern is None:
            return None
        out["pattern"] = pattern
    if "enum" in rules:
        enum = rules["enum"]
        if type(enum) not in (list, tuple) or not enum \
                or len(enum) > MAX_ENUM:
            return None
        copied = []
        for item in enum:
            if item is not None and type(item) not in \
                    (str, int, float, bool):
                return None
            if type(item) is float and not math.isfinite(item):
                return None
            if type(item) is int and item.bit_length() > 1024:
                return None
            if type(item) is str and (len(item) > MAX_ENUM_TEXT
                                      or _unsafe_text(item)):
                return None
            copied.append(item + 0.0 if type(item) is float else item)
        out["enum"] = copied
    if "type" in out and "enum" in out:
        expected = TYPE_MAP[out["type"]]
        if not any(value_matches_type(item, expected)
                   for item in out["enum"]):
            # Wholly unsatisfiable: no enum value can ever pass
            # the declared type (schema-check-e).
            return None
    return out


def schema_fields_or_none(schema: Any) -> Optional[Dict[str, Dict[str, Any]]]:
    """Judged deep copy of ``{"fields": {...}}`` or None.

    Unknown rule keys/types, garbage bounds/patterns/enums and
    ``"false"`` required flags are refused here, so a bad schema can
    never silently validate everything at record time.
    """
    if type(schema) is not dict \
            or any(type(k) is not str for k in schema) \
            or set(schema) - {"fields"}:
        return None
    fields = schema.get("fields", {})
    if type(fields) is not dict or len(fields) > MAX_FIELDS:
        return None
    out: Dict[str, Dict[str, Any]] = {}
    for field, rules in fields.items():
        label = _label_or_none(field)
        judged = _rule_or_none(rules)
        if label is None or judged is None or label in out:
            # Duplicate normalised labels must not silently
            # overwrite an earlier field's rules.
            return None
        out[label] = judged
    return out


MAX_JSON_SCHEMA_NODES = 4096
MAX_JSON_SCHEMA_DEPTH = 64

_JSON_SCHEMA_TYPES = {"string", "number", "integer", "boolean",
                      "object", "array", "null"}
_JSON_SCHEMA_KEYWORDS = {
    "$ref", "$defs", "definitions", "$anchor", "$dynamicRef",
    "$dynamicAnchor", "$id", "$schema", "$vocabulary", "$comment",
    "type", "enum", "const", "properties", "patternProperties",
    "additionalProperties", "additionalItems", "propertyNames",
    "required", "dependentRequired", "dependentSchemas",
    "dependencies", "unevaluatedProperties", "items", "prefixItems",
    "contains", "minContains", "maxContains", "unevaluatedItems",
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
    "multipleOf", "minLength", "maxLength", "pattern", "format",
    "minItems", "maxItems", "uniqueItems", "minProperties",
    "maxProperties", "title", "description", "default", "examples",
    "example", "readOnly", "writeOnly", "deprecated",
    "contentEncoding", "contentMediaType", "contentSchema",
    "discriminator", "xml", "externalDocs", "nullable",
}
_SUBSCHEMA_KEYS = {
    "additionalProperties", "additionalItems", "unevaluatedProperties",
    "items", "contains", "propertyNames", "not", "if", "then",
    "else", "contentSchema", "unevaluatedItems",
}
_SCHEMA_LIST_KEYS = {"allOf", "anyOf", "oneOf", "prefixItems"}
_SCHEMA_MAP_KEYS = {"properties", "patternProperties", "$defs",
                    "definitions", "dependentSchemas"}
_NUMBER_KEYS = {"minimum", "maximum", "exclusiveMinimum",
                "exclusiveMaximum", "multipleOf"}
_COUNT_KEYS = {"minLength", "maxLength", "minItems", "maxItems",
               "minProperties", "maxProperties", "minContains",
               "maxContains"}
_TEXT_KEYS = {"$ref", "$dynamicRef", "$anchor", "$dynamicAnchor",
              "$id", "$schema", "$comment", "format", "title",
              "description", "contentEncoding", "contentMediaType"}
_BOOL_KEYS = {"readOnly", "writeOnly", "deprecated", "uniqueItems",
              "nullable"}


def _decoded_key(key: str) -> str:
    """Entity/percent/escape-decoded copy for shadow judgement."""
    if not any(ch in key for ch in "%&\\"):
        return key
    import html
    from urllib.parse import unquote

    decoded = key
    for _ in range(3):
        nxt = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)),
            unquote(html.unescape(decoded)))
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


_ANCHOR_RE = re.compile(r"[A-Za-z_][-A-Za-z0-9._]*\Z")
_KEYWORD_RE = re.compile(r"\$?[A-Za-z][A-Za-z0-9_.\-]*\Z")
_FORMAT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]*\Z")
_LOCAL_REF_RE = re.compile(
    r"#(?:/[A-Za-z0-9_.\-~!$&'()*+,;=:@%]*)*\Z")


def _identity_key(text: str) -> str:
    """Decoded, filler-stripped identity for shadow duplicates.

    ``&#97;`` / ``%61`` / ``=61`` beside ``a`` is one property
    (schema-check-e); case-distinct and accented names keep.
    Decoding delegates to the protocol authority.
    """
    from .principal_names import _INVISIBLE_FILLERS
    from .protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text) if len(text) <= 4096 else text
    if "=" in decoded:
        decoded = re.sub(
            r"=([0-9A-Fa-f]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
    return "".join(
        ch for ch in decoded
        if ch not in _INVISIBLE_FILLERS
        and unicodedata.category(ch) != "Cf")


def _has_filler(text: str) -> bool:
    from .principal_names import _INVISIBLE_FILLERS

    return any(ch in _INVISIBLE_FILLERS for ch in text)


def _local_ref_ok(text: str) -> bool:
    """Local fragment refs only; external refs fetch/fail-open.

    ``file:`` / ``javascript:`` / ``http://evil`` / ``../`` refs
    rode schema acceptance into the validator library, which
    resolves (or tries to fetch) them at validation time
    (schema-check-e).  ``#``, ``#anchor`` and ``#/$defs/name``
    keep; encoded traversal segments refuse.
    """
    if text == "#":
        return True
    if text.startswith("#") and _ANCHOR_RE.match(text[1:]):
        return True
    if not _LOCAL_REF_RE.match(text):
        return False
    from urllib.parse import unquote

    for segment in text[2:].split("/"):
        decoded = unquote(segment)
        if decoded in DOT_SEGMENTS \
                or any(ch in decoded for ch in "/\\\x00"):
            return False
        if re.search(r"%(2e|2f|5c)", decoded, re.IGNORECASE):
            return False
    return True


def _json_type_matches(value: Any, name: str) -> bool:
    if name == "string":
        return type(value) is str
    if name == "integer":
        return (type(value) is int
                or (type(value) is float and value.is_integer()))
    if name == "number":
        return type(value) in (int, float)
    if name == "boolean":
        return type(value) is bool
    if name == "object":
        return type(value) is dict
    if name == "array":
        return type(value) is list
    return value is None


def json_schema_or_none(schema: Any) -> Optional[Dict[str, Any]]:
    """Judged deep copy of a JSON Schema dict, or None.

    A bool/str/list schema, cyclic or over-deep schema, non-string
    keys, and non-finite floats anywhere (a NaN ``maximum`` bound
    passes everything) are garbage definitions, refused here so the
    validator library never crashes or fail-opens on them.  Exact
    types only (evil subclass hooks never run); strings are bounded
    in total and secret-shaped/bidi/surrogate text and astronomical
    ints never ride into the validator or its error echoes.

    Schema-position judgement (schema-check-d): a shadow spelling
    of a known keyword (fullwidth ``ｔｙｐｅ``, ``Type``,
    ``max_length``, ``typ&#101;``) is ignored by the validator
    library, so the constraint silently dropped and anything
    passed; garbage keyword values did the same (``properties: []``,
    ``additionalProperties: "false"``, ``allOf: []``,
    ``exclusiveMinimum: true``, ``enum: "abc"`` char membership,
    ``required: "a"`` char iteration).  Both refuse here.
    Property names and const/default data keys are not keywords
    and keep; unknown vendor keywords keep.  Keyword semantics
    otherwise stay with the mature jsonschema library.
    """
    if type(schema) is not dict:
        return None
    seen: set = set()
    anchors: set = set()
    nodes = [0]
    chars = [0]

    def judged_text(text: str, cap: int) -> str:
        chars[0] += len(text)
        if len(text) > cap or chars[0] > MAX_JSON_SCHEMA_CHARS \
                or _unsafe_text(text):
            raise ValueError
        return text

    def enter(node: Any, depth: int) -> None:
        nodes[0] += 1
        if nodes[0] > MAX_JSON_SCHEMA_NODES \
                or depth > MAX_JSON_SCHEMA_DEPTH:
            raise ValueError
        if type(node) in (dict, list, tuple):
            if id(node) in seen:
                raise ValueError
            seen.add(id(node))

    def walk_data(node: Any, depth: int) -> Any:
        enter(node, depth)
        try:
            if type(node) is dict:
                out = {}
                for key, value in node.items():
                    if type(key) is not str:
                        raise ValueError
                    out[judged_text(key, 512)] = walk_data(
                        value, depth + 1)
                return out
            if type(node) in (list, tuple):
                return [walk_data(item, depth + 1) for item in node]
            if type(node) is float and not math.isfinite(node):
                raise ValueError
            if type(node) is int and node.bit_length() > 1024:
                raise ValueError
            if type(node) is str:
                return judged_text(node, MAX_JSON_SCHEMA_STRING)
            if node is None or type(node) in (int, float, bool):
                return node + 0.0 if type(node) is float else node
            raise ValueError
        finally:
            if type(node) in (dict, list, tuple):
                seen.discard(id(node))

    def walk_schema_or_bool(node: Any, depth: int) -> Any:
        if type(node) is bool:
            enter(node, depth)
            return node
        if type(node) is not dict:
            raise ValueError
        return walk_schema(node, depth)

    def walk_schema_list(node: Any, depth: int) -> Any:
        if type(node) not in (list, tuple) or not node:
            raise ValueError
        enter(node, depth)
        try:
            return [walk_schema_or_bool(item, depth + 1)
                    for item in node]
        finally:
            seen.discard(id(node))

    def walk_schema_map(node: Any, depth: int, patterns: bool) -> Any:
        if type(node) is not dict:
            raise ValueError
        enter(node, depth)
        try:
            out = {}
            identities = {}
            for key, value in node.items():
                if type(key) is not str:
                    raise ValueError
                judged = judged_text(key, 512)
                if patterns:
                    try:
                        re.compile(judged)
                    except re.error:
                        raise ValueError from None
                    if catastrophic_pattern(judged):
                        raise ValueError
                else:
                    if _has_filler(judged):
                        raise ValueError
                    identity = _identity_key(judged)
                    if identity in identities \
                            and identities[identity] != judged:
                        raise ValueError
                    identities[identity] = judged
                out[judged] = walk_schema_or_bool(value, depth + 1)
            return out
        finally:
            seen.discard(id(node))

    def walk_string_list(node: Any, depth: int) -> Any:
        judged = walk_data(node, depth)
        if type(judged) is not list \
                or any(type(item) is not str for item in judged) \
                or len(set(judged)) != len(judged) \
                or any(_has_filler(item) for item in judged) \
                or len({_identity_key(item) for item in judged}) \
                != len(judged):
            raise ValueError
        return judged

    def walk_schema(node: Dict[str, Any], depth: int) -> Any:
        enter(node, depth)
        try:
            out = {}
            for key, value in node.items():
                if type(key) is not str:
                    raise ValueError
                judged_key = judged_text(key, 512)
                if judged_key not in _JSON_SCHEMA_KEYWORDS:
                    if not _KEYWORD_RE.match(judged_key):
                        raise ValueError
                    decoded = _decoded_key(judged_key)
                    if decoded in _JSON_SCHEMA_KEYWORDS \
                            or shadow_known_key(
                                decoded, _JSON_SCHEMA_KEYWORDS):
                        raise ValueError
                if judged_key in _SUBSCHEMA_KEYS:
                    out[judged_key] = walk_schema_or_bool(
                        value, depth + 1)
                elif judged_key in _SCHEMA_LIST_KEYS:
                    out[judged_key] = walk_schema_list(
                        value, depth + 1)
                elif judged_key in _SCHEMA_MAP_KEYS:
                    out[judged_key] = walk_schema_map(
                        value, depth + 1,
                        judged_key == "patternProperties")
                elif judged_key == "dependentRequired":
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not dict or any(
                            type(v) is not list
                            or any(type(i) is not str for i in v)
                            or len(set(v)) != len(v)
                            or any(_has_filler(i) for i in v)
                            or len({_identity_key(i) for i in v})
                            != len(v)
                            for v in judged.values()) \
                            or any(_has_filler(k) for k in judged) \
                            or len({_identity_key(k) for k in judged}) \
                            != len(judged):
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key == "dependencies":
                    if type(value) is not dict:
                        raise ValueError
                    enter(value, depth + 1)
                    try:
                        deps = {}
                        for dep_key, dep_value in value.items():
                            if type(dep_key) is not str:
                                raise ValueError
                            dep_judged = judged_text(dep_key, 512)
                            if type(dep_value) in (list, tuple):
                                deps[dep_judged] = walk_string_list(
                                    dep_value, depth + 2)
                            else:
                                deps[dep_judged] = \
                                    walk_schema_or_bool(
                                        dep_value, depth + 2)
                        out[judged_key] = deps
                    finally:
                        seen.discard(id(value))
                elif judged_key == "type":
                    judged = walk_data(value, depth + 1)
                    names = [judged] if type(judged) is str else judged
                    if type(names) is not list or not names \
                            or any(name not in _JSON_SCHEMA_TYPES
                                   for name in names) \
                            or len(set(names)) != len(names):
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key == "enum":
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not list or not judged:
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key == "required":
                    out[judged_key] = walk_string_list(
                        value, depth + 1)
                elif judged_key in _NUMBER_KEYS:
                    judged = walk_data(value, depth + 1)
                    if type(judged) not in (int, float) \
                            or finite_or_none(judged) is None \
                            or (judged_key == "multipleOf"
                                and (judged <= 0
                                     or judged < 2.2250738585072014e-308)):
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key in _COUNT_KEYS:
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not int \
                            or not 0 <= judged <= MAX_LENGTH_BOUND:
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key == "pattern":
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not str:
                        raise ValueError
                    try:
                        re.compile(judged)
                    except re.error:
                        raise ValueError from None
                    if catastrophic_pattern(judged):
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key in _TEXT_KEYS:
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not str:
                        raise ValueError
                    if judged_key in ("$ref", "$dynamicRef") \
                            and not _local_ref_ok(judged):
                        raise ValueError
                    if judged_key in ("$anchor", "$dynamicAnchor"):
                        if not _ANCHOR_RE.match(judged) \
                                or judged in anchors:
                            raise ValueError
                        anchors.add(judged)
                    if judged_key == "$id" and not (
                            _openapi_url_ok(judged)
                            or re.match(
                                r"urn:[A-Za-z0-9][A-Za-z0-9\-]*:"
                                r"[^\s#]+\Z", judged)) \
                            or judged_key == "$id" \
                            and "#" in judged.rstrip("#"):
                        raise ValueError
                    if judged_key == "$schema" and not (
                            judged.startswith(HTTP_SCHEME_PREFIXES)
                            and _openapi_url_ok(judged)):
                        raise ValueError
                    if judged_key in ("format", "contentEncoding") \
                            and not _FORMAT_RE.match(judged):
                        raise ValueError
                    if judged_key == "contentMediaType" \
                            and not _MEDIA_TYPE_RE.match(judged):
                        raise ValueError
                    out[judged_key] = judged
                elif judged_key in ("discriminator", "externalDocs",
                                    "xml"):
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not dict:
                        raise ValueError
                    if judged_key == "discriminator":
                        name = judged.get("propertyName")
                        mapping = judged.get("mapping", {})
                        if set(judged) - {"propertyName", "mapping"} \
                                or type(name) is not str \
                                or not re.match(
                                    r"[A-Za-z0-9_][A-Za-z0-9_.\-]*\Z",
                                    name) \
                                or type(mapping) is not dict \
                                or any(type(v) is not str or not v
                                       for v in mapping.values()):
                            raise ValueError
                    elif judged_key == "externalDocs":
                        if set(judged) - {"description", "url"} \
                                or not _openapi_url_ok(
                                    judged.get("url")):
                            raise ValueError
                    else:
                        if set(judged) - {"name", "namespace",
                                          "prefix", "attribute",
                                          "wrapped"} \
                                or any(
                                    key in judged
                                    and type(judged[key]) is not bool
                                    for key in ("attribute",
                                                "wrapped")) \
                                or any(
                                    key in judged
                                    and (type(judged[key]) is not str
                                         or not _FORMAT_RE.match(
                                             judged[key]))
                                    for key in ("name", "prefix")):
                            raise ValueError
                    out[judged_key] = judged
                elif judged_key in _BOOL_KEYS:
                    judged = walk_data(value, depth + 1)
                    if type(judged) is not bool:
                        raise ValueError
                    out[judged_key] = judged
                else:
                    # const/default/examples/discriminator/vendor
                    # keywords: data, judged for shape/secret only.
                    out[judged_key] = walk_data(value, depth + 1)
            for lo_key, hi_key in (("minLength", "maxLength"),
                                   ("minItems", "maxItems"),
                                   ("minProperties", "maxProperties"),
                                   ("minContains", "maxContains"),
                                   ("minimum", "maximum")):
                if lo_key in out and hi_key in out \
                        and out[lo_key] > out[hi_key]:
                    raise ValueError
            for lo_key, hi_key in (("exclusiveMinimum", "maximum"),
                                   ("minimum", "exclusiveMaximum"),
                                   ("exclusiveMinimum",
                                    "exclusiveMaximum")):
                if lo_key in out and hi_key in out \
                        and out[lo_key] >= out[hi_key]:
                    raise ValueError
            if "type" in out:
                names = out["type"] if type(out["type"]) is list \
                    else [out["type"]]
                if "enum" in out and not any(
                        _json_type_matches(item, name)
                        for item in out["enum"] for name in names):
                    raise ValueError
                if "const" in out and not any(
                        _json_type_matches(out["const"], name)
                        for name in names):
                    raise ValueError
            return out
        finally:
            seen.discard(id(node))

    try:
        judged = walk_schema(schema, 0)
    except (ValueError, RecursionError):
        return None
    return judged if type(judged) is dict else None


_OPENAPI_METHODS = ("get", "post", "put", "delete", "patch", "head",
                    "options", "trace")
_OPENAPI_VERSION_RE = re.compile(
    r"3\.(0|[1-9][0-9]{0,2})(\.(0|[1-9][0-9]{0,2}))?\Z")
_OPERATION_ID_RE = re.compile(
    r"[A-Za-z0-9]([A-Za-z0-9_.\-]*[A-Za-z0-9])?\Z")
_PARAMETER_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]*\Z")
# FastAPI-generated operationIds are long snake_case identifiers
# (cloud_backup_overview_v1_owner_cloud_backup_get); the labelled
# secret authority reads label word + long tail as a labelled value
# and refused the real contract, so generate_api_client.py was
# fail-closed on HEAD (oldapi proof21/22 20261229).  Only the pure
# generated shape is exempt, and only on this face: every segment
# is a bounded alpha word or a v1/a2a/layer0-style marker, no
# secret-prefix segment, no label segment pair (magic_link /
# api_key), and the redaction + distill secret authorities still
# refuse independently (sk_live_/ghp_ never ride).
_GENERATED_OPERATION_ID_RE = re.compile(
    r"[a-z]{2,16}(?:_+[a-z]{1,16}|_+(?:v[0-9]|a[0-9][a-z]"
    r"|layer[0-9]))+\Z")
_SECRET_PREFIX_SEGMENTS = frozenset(SECRET_PREFIX_SEGMENTS)
_LABEL_SEGMENT_PAIRS = frozenset({
    MAGIC_LINK_PAIR, ("api", "key"), ("access", "key"),
    ("private", "key"), ("secret", "key"), ("invite", "code"),
    ("reset", "code"), ("tax", "id"), ("ssh", "key")})


def _operation_id_unsafe(text: str) -> bool:
    if not _unsafe_text(text):
        return False
    if not _GENERATED_OPERATION_ID_RE.match(text):
        return True
    segments = [seg for seg in text.split("_") if seg]
    if segments[0] in _SECRET_PREFIX_SEGMENTS or any(
            pair in _LABEL_SEGMENT_PAIRS
            for pair in zip(segments, segments[1:])):
        return True
    from .distill_value import secret_shaped
    from .redaction import contains_secret

    return contains_secret(text) or secret_shaped(text)


_OPENAPI_OPERATION_KEYS = {
    "operationId", "summary", "description", "parameters",
    "requestBody", "responses", "tags", "deprecated", "security",
    "servers", "externalDocs", "callbacks"}
_OPENAPI_PARAMETER_KEYS = {
    "name", "in", "required", "schema", "description", "deprecated",
    "example", "examples", "content", "style", "explode",
    "allowEmptyValue", "allowReserved"}
_TEMPLATE_VAR_RE = re.compile(r"[A-Za-z0-9_]+\Z")


def _filler_text(text: str) -> bool:
    """Invisible filler glyphs (principal authority set)."""
    from .principal_names import _INVISIBLE_FILLERS

    return any(ch in _INVISIBLE_FILLERS for ch in text)


def _decoded_text(text: str) -> str:
    from .protocol_value import decoded_identity_text

    return decoded_identity_text(text)


def openapi_version_or_none(value: Any) -> Optional[str]:
    """Judged OpenAPI 3.x version text, else None.

    A bare ``^3\\.`` prefix accepted ``3.``, ``3.evil``, a 100k-digit
    version and a secret-shaped newline tail as a valid contract.
    Only exact bounded ``3.<minor>[.<patch>]`` rides.
    """
    if type(value) is not str or len(value) > 16 \
            or _unsafe_text(value) \
            or not _OPENAPI_VERSION_RE.match(value):
        return None
    return value


# Pure route-template shape (proof21, 2026-12-31): long paths such
# as /v1/owner/backup/import-existing trip the session secret-shape
# length heuristic although every segment is a bounded alpha word
# or template variable.  Mirror the operationId exemption: only
# the pure route shape is exempt, no secret-prefix/label segment,
# and the redaction + distill authorities still refuse.
_ROUTE_PATH_RE = re.compile(
    r"/(?:[a-z][a-z0-9-]{0,30}[a-z0-9]|[a-z][0-9]|[a-z]"
    r"|\{[A-Za-z][A-Za-z0-9_]{0,30}\})"
    r"(?:/(?:[a-z][a-z0-9-]{0,30}[a-z0-9]|[a-z][0-9]|[a-z]"
    r"|\{[A-Za-z][A-Za-z0-9_]{0,30}\}))*\Z")


def _openapi_path_unsafe(path: str) -> bool:
    if not _unsafe_text(path):
        return False
    if not _ROUTE_PATH_RE.match(path):
        return True
    segments = [seg for seg in re.split(r"[/_\-{}]", path) if seg]
    if segments and segments[0] in _SECRET_PREFIX_SEGMENTS:
        return True
    if any(pair in _LABEL_SEGMENT_PAIRS
           for pair in zip(segments, segments[1:])):
        return True
    from .distill_value import secret_shaped
    from .redaction import contains_secret

    return contains_secret(path) or secret_shaped(path)


def _openapi_path_ok(path: str) -> bool:
    """One judged OpenAPI path template.

    Paths are emitted verbatim into the generated client, so a
    scheme/authority, query, fragment, whitespace, quote, backslash,
    dot segment, empty segment or unbalanced/duplicate template
    variable is garbage, never a route.
    """
    if not path.startswith("/") or _openapi_path_unsafe(path):
        return False
    if any(ch in path for ch in ' \t"\\?#<>`|^'):
        return False
    # Shadow whitespace (NBSP/ideographic space) and fullwidth
    # slash/backslash are the same separator dressing
    # (openapi-check 20261228): they rode verbatim into the
    # generated client as a route no server matches.
    if any(unicodedata.category(ch) == "Zs" for ch in path):
        return False
    if any(ch not in "/\\" and unicodedata.normalize("NFKC", ch)
           in ("/", "\\") for ch in path):
        return False
    # Variant slash/dot, filler glyphs and entity/QP spellings
    # are a second route beside the bare spelling
    # (openapi-check-c 20261228).
    if _filler_text(path) or any(
            ch in "\u2044\u2215\u29f8\u29f5\uff3c\u3002\uff0e"
            for ch in path):
        return False
    import html as _html

    if _html.unescape(path) != path or re.search(
            r"=[0-9A-Fa-f]{2}", path):
        return False
    if "//" in path:
        return False
    # Encoded traversal is the same traversal (schema-check-d):
    # ``/%2e%2e/admin`` and ``%2f``/``%5c`` segment smuggling rode
    # the literal dot-segment check into the generated client.
    # Double-encoded (``%252e%252e``) and encoded template braces
    # (``%7Bid%7D``) are the same smuggling one decode later
    # (openapi-check 20261228).
    from urllib.parse import unquote

    for segment in path.split("/"):
        decoded = unquote(segment)
        if decoded in DOT_SEGMENTS \
                or any(ch in decoded for ch in "/\\\x00"):
            return False
        if re.search(r"%(2e|2f|5c)", decoded, re.IGNORECASE):
            return False
        if re.search(r"%(7b|7d)", segment, re.IGNORECASE):
            return False
    seen_vars = set()
    index = 0
    while index < len(path):
        ch = path[index]
        if ch == "%":
            if not re.match(r"[0-9A-Fa-f]{2}", path[index + 1:index + 3]):
                return False
            index += 3
            continue
        if ch == "{":
            end = path.find("}", index + 1)
            if end < 0:
                return False
            var = path[index + 1:end]
            if not _TEMPLATE_VAR_RE.match(var) or var in seen_vars:
                return False
            seen_vars.add(var)
            index = end + 1
            continue
        if ch == "}":
            return False
        index += 1
    return True


def _canonical_openapi_path(path: str) -> str:
    """Route identity for duplicate judgement only.

    Percent/fullwidth spellings and template variable names are
    one route (``/users/{id}`` beside ``/users/{userId}`` under
    the same method is ambiguous); stored text never rewrites.
    """
    from urllib.parse import unquote

    folded = unicodedata.normalize("NFKC", unquote(path))
    return re.sub(r"\{[^}]+\}", "{}", folded)


def _unsafe_prose(text: str) -> bool:
    """Multiline description prose judgement.

    Descriptions are not emitted into the generated client and
    legitimately span lines; the plain secret scan also
    false-positives on Chinese prose (``Key：验活…`` /
    ``令牌：…`` read as key:value) in the real contract, so
    prose is judged for control/bidi/surrogate dressing only,
    newline/tab excepted (openapi-check 20261228).  Summary
    stays under the full ``_unsafe_text`` judgement.
    """
    return any(ch not in "\n\t" and unicodedata.category(ch)
               in _UNSAFE_CATEGORIES for ch in text)


_EXTENSION_KEY_RE = re.compile(r"x-[A-Za-z0-9][A-Za-z0-9_.\-]*\Z")
_MEDIA_TYPE_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*"
    r"/[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*"
    r"(;[ \t]*[A-Za-z0-9\-]+=[A-Za-z0-9\-._]+)*\Z")
_RESPONSE_CODE_RE = re.compile(r"default|[1-5][0-9][0-9]|[1-5]XX\Z")


def _openapi_data_ok(value: Any, depth: int = 0,
                     budget: Optional[List[int]] = None) -> bool:
    """Bounded example/extension data: secret text never rides.

    Extension values and examples were wholly unjudged, so a
    secret-shaped ``x-note`` / example rode spec acceptance
    (openapi-check-b 20261228).
    """
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is str:
        return len(value) <= 16384 and not _unsafe_text(value) \
            and not _filler_text(value)
    if type(value) is int:
        return value.bit_length() <= 1024
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is list:
        return len(value) <= 256 and all(
            _openapi_data_ok(item, depth + 1, budget) for item in value)
    if type(value) is dict:
        if len(value) > 256:
            return False
        seen = set()
        for key, item in value.items():
            if type(key) is not str or len(key) > 512 \
                    or _unsafe_text(key) or _filler_text(key):
                return False
            # Encoded/shadow duplicate keys are one identity
            # (openapi-check-c 20261228).
            identity = squashed_key(_decoded_text(key))
            if identity and identity in seen:
                return False
            seen.add(identity)
            if not _openapi_data_ok(item, depth + 1, budget):
                return False
        return True
    return False


def _openapi_keys_ok(entry: Dict[str, Any], allowed: Any) -> bool:
    """Exact keys plus judged ``x-`` extensions only."""
    for key, value in entry.items():
        if type(key) is not str:
            return False
        if key.startswith("x-"):
            if len(key) > 128 or not _EXTENSION_KEY_RE.match(key) \
                    or _unsafe_text(key) \
                    or not _openapi_data_ok(value):
                return False
        elif key not in allowed:
            return False
    return True


def _openapi_url_ok(url: Any) -> bool:
    """Judged declaration URL (server/externalDocs/contact)."""
    if type(url) is not str or not url or len(url) > 2048 \
            or _unsafe_text(url) \
            or any(ch in url for ch in ' \t"\\<>`|^#') \
            or any(unicodedata.category(ch) == "Zs" for ch in url):
        return False
    # Template variables must be balanced judged names.
    index = 0
    while index < len(url):
        if url[index] == "{":
            end = url.find("}", index + 1)
            if end < 0 or not _TEMPLATE_VAR_RE.match(
                    url[index + 1:end]):
                return False
            index = end + 1
        elif url[index] == "}":
            return False
        else:
            index += 1
    if url.startswith(HTTP_SCHEME_PREFIXES):
        authority = url.split("://", 1)[1].split("/", 1)[0]
        if not authority or "@" in authority or "%" in authority:
            return False
        host = authority
        if ":" in authority.rsplit("}", 1)[-1]:
            host, _, port = authority.rpartition(":")
            if not port.isdigit() or not 1 <= int(port) <= 65535 \
                    or (len(port) > 1 and port.startswith("0")):
                return False
        # Numeric host spellings (2130706433 / 0x7f000001 /
        # 127.1) are a second loopback identity beside the
        # dotted quad (openapi-check-c 20261228).
        if "{" not in host and re.match(
                r"(0[xX][0-9A-Fa-f]+|[0-9]+(\.[0-9]+){0,2})\Z",
                host):
            return False
        if "{" not in host and not re.match(
                r"(\[[0-9A-Fa-f:]+\]|[A-Za-z0-9]"
                r"([A-Za-z0-9\-]*[A-Za-z0-9])?"
                r"(\.[A-Za-z0-9]([A-Za-z0-9\-]*[A-Za-z0-9])?)*)\Z",
                host):
            return False
        return True
    if not url.startswith("/") or url.startswith("//"):
        return False
    from urllib.parse import unquote

    return all(unquote(segment) not in DOT_SEGMENTS
               and not re.search(r"%(2e|2f|5c)", segment,
                                 re.IGNORECASE)
               for segment in url.split("/"))


def _openapi_schema_data_ok(value: Any, depth: int = 0,
                            budget: Optional[List[int]] = None) -> bool:
    """Media schema data scan, title/description prose excepted.

    The real contract's ``Set Password`` titles false-positive
    the secret scan; prose is control-judged only, every other
    string (const/enum/default) keeps the full judgement.
    """
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 12:
        return False
    if type(value) is dict:
        if len(value) > 256:
            return False
        for key, item in value.items():
            if type(key) is not str or len(key) > 512 \
                    or _unsafe_text(key):
                return False
            if key in ("$ref", "$dynamicRef") \
                    and type(item) is str:
                # External refs ride into validators that fetch
                # them (openapi-check-c 20261228); local only.
                # A property *named* $ref carries a schema dict
                # and recurses below instead.
                if not item.startswith("#") \
                        or _unsafe_text(item) or _filler_text(item):
                    return False
            elif key == "pattern" and type(item) is str \
                    and catastrophic_pattern(item):
                return False
            elif key == "patternProperties" \
                    and type(item) is dict and any(
                        catastrophic_pattern(pat)
                        for pat in item if type(pat) is str):
                return False
            elif key in ("title", "description") \
                    and type(item) is str:
                # A property named title/description carries a
                # schema dict (real contract) and recurses.
                if len(item) > 16384 or _unsafe_prose(item):
                    return False
            elif not _openapi_schema_data_ok(item, depth + 1, budget):
                return False
        return True
    if type(value) is list:
        return len(value) <= 256 and all(
            _openapi_schema_data_ok(item, depth + 1, budget)
            for item in value)
    return _openapi_data_ok(value, depth, budget)


def _openapi_example_ok(value: Any) -> bool:
    if type(value) is not dict or not _openapi_keys_ok(
            value, ("summary", "description", "value",
                    "externalValue")):
        return False
    for field in ("summary", "description"):
        if field in value and (type(value[field]) is not str
                               or len(value[field]) > 4096
                               or _unsafe_prose(value[field])):
            return False
    if "value" in value and not _openapi_data_ok(value["value"]):
        return False
    if "externalValue" in value and not _openapi_url_ok(
            value["externalValue"]):
        return False
    return True


def _openapi_examples_ok(value: Any) -> bool:
    if type(value) is not dict or len(value) > 64:
        return False
    return all(
        type(name) is str and _PARAMETER_NAME_RE.match(name)
        and _openapi_example_ok(example)
        for name, example in value.items())


def _openapi_header_ok(value: Any) -> bool:
    """Judged header object (response/component/encoding)."""
    if type(value) is not dict or not _openapi_keys_ok(
            value, ("description", "required", "deprecated",
                    "schema", "example", "examples", "content",
                    "style", "explode", "allowEmptyValue",
                    "allowReserved")):
        return False
    for flag in ("required", "deprecated", "explode",
                 "allowEmptyValue", "allowReserved"):
        if flag in value and type(value[flag]) is not bool:
            return False
    if "description" in value and (
            type(value["description"]) is not str
            or len(value["description"]) > 4096
            or _unsafe_prose(value["description"])):
        return False
    if "style" in value and value["style"] not in (
            "matrix", "label", "form", "simple",
            "spaceDelimited", "pipeDelimited", "deepObject"):
        return False
    if "schema" in value and \
            json_schema_or_none(value["schema"]) is None:
        return False
    if "example" in value and not _openapi_data_ok(value["example"]):
        return False
    if "examples" in value and not _openapi_examples_ok(
            value["examples"]):
        return False
    if "content" in value and (
            "schema" in value or not _openapi_media_content_ok(
                value["content"], single=True)):
        return False
    return True


def _openapi_link_ok(value: Any) -> bool:
    """Judged link object: local operation reference only."""
    if type(value) is not dict or not _openapi_keys_ok(
            value, ("operationId", "operationRef", "description",
                    "parameters", "requestBody", "server")):
        return False
    if ("operationId" in value) == ("operationRef" in value):
        return False
    if "operationId" in value:
        text = value["operationId"]
        if type(text) is not str or len(text) > 512 \
                or _unsafe_text(text) \
                or not _OPERATION_ID_RE.match(text):
            return False
    if "operationRef" in value:
        text = value["operationRef"]
        if type(text) is not str or len(text) > 2048 \
                or not text.startswith("#") or _unsafe_text(text) \
                or _filler_text(text):
            return False
    if "description" in value and (
            type(value["description"]) is not str
            or len(value["description"]) > 4096
            or _unsafe_prose(value["description"])):
        return False
    for field in ("parameters", "requestBody"):
        if field in value and not _openapi_data_ok(value[field]):
            return False
    if "server" in value and not _openapi_servers_ok(
            [value["server"]]):
        return False
    return True


def _openapi_media_content_ok(value: Any, single: bool = False) -> bool:
    """Judged content map: media type + example/schema shapes.

    ``content: {"evil": {}}`` and secret examples rode acceptance
    (openapi-check-b 20261228).  Inline schemas are data-judged
    only: the real contract's ``Set Password`` titles false-
    positive the full schema judgement, honestly not deep-judged.
    """
    if type(value) is not dict or not value or len(value) > 64:
        return False
    if single and len(value) != 1:
        return False
    seen_media = set()
    for media_type, media in value.items():
        if type(media_type) is not str or len(media_type) > 256 \
                or not _MEDIA_TYPE_RE.match(media_type) \
                or _unsafe_text(media_type):
            return False
        # Parameter dressing is one media identity beside the
        # bare type (openapi-check-c 20261228).
        canonical = media_type.split(";", 1)[0].strip().casefold()
        if canonical in seen_media:
            return False
        seen_media.add(canonical)
        if type(media) is not dict or not _openapi_keys_ok(
                media, ("schema", "example", "examples", "encoding")):
            return False
        if "schema" in media and (
                type(media["schema"]) is not dict
                or not _openapi_schema_data_ok(media["schema"])):
            return False
        if "example" in media and not _openapi_data_ok(media["example"]):
            return False
        if "examples" in media and not _openapi_examples_ok(
                media["examples"]):
            return False
        if "encoding" in media:
            encoding = media["encoding"]
            if type(encoding) is not dict or len(encoding) > 64:
                return False
            for name, item in encoding.items():
                if type(name) is not str \
                        or not _PARAMETER_NAME_RE.match(name) \
                        or type(item) is not dict \
                        or not _openapi_keys_ok(
                            item, ("contentType", "headers", "style",
                                   "explode", "allowReserved")):
                    return False
                if "contentType" in item and (
                        type(item["contentType"]) is not str
                        or len(item["contentType"]) > 256
                        or not _MEDIA_TYPE_RE.match(
                            item["contentType"])):
                    return False
                if "style" in item and item["style"] not in (
                        "matrix", "label", "form", "simple",
                        "spaceDelimited", "pipeDelimited",
                        "deepObject"):
                    return False
                for flag in ("explode", "allowReserved"):
                    if flag in item and type(item[flag]) is not bool:
                        return False
                if "headers" in item:
                    headers = item["headers"]
                    if type(headers) is not dict \
                            or len(headers) > 64 or any(
                                type(hname) is not str
                                or not _PARAMETER_NAME_RE.match(hname)
                                or not _openapi_header_ok(hitem)
                                for hname, hitem in headers.items()):
                        return False
    return True


def _openapi_responses_ok(value: Any) -> bool:
    """Judged responses map (present-field judgement).

    Garbage status keys, description-less responses and secret
    descriptions/examples rode acceptance; an empty map read as
    a real operation (openapi-check-b 20261228).
    """
    if type(value) is not dict or not value or len(value) > 64:
        return False
    seen_codes = set()
    for code, response in value.items():
        canonical = str(code).casefold()
        if canonical in seen_codes:
            return False
        # A range code beside a specific code in its range is
        # two answers for one status (openapi-check-c).
        if canonical.endswith("xx") and any(
                seen[:1] == canonical[:1] and seen.isdigit()
                for seen in seen_codes):
            return False
        if canonical.isdigit() and any(
                seen.endswith("xx") and seen[:1] == canonical[:1]
                for seen in seen_codes):
            return False
        seen_codes.add(canonical)
        if type(code) is int:
            if not 100 <= code <= 599:
                return False
        elif type(code) is not str or not _RESPONSE_CODE_RE.match(code):
            return False
        if type(response) is not dict or not _openapi_keys_ok(
                response, ("description", "content", "headers",
                           "links")):
            return False
        description = response.get("description")
        if type(description) is not str or len(description) > 4096 \
                or _unsafe_prose(description) \
                or _unsafe_text(description):
            return False
        if "content" in response and not _openapi_media_content_ok(
                response["content"]):
            return False
        for map_key, judge in (("headers", _openapi_header_ok),
                               ("links", _openapi_link_ok)):
            if map_key in response:
                entries = response[map_key]
                if type(entries) is not dict or len(entries) > 64 or any(
                        type(name) is not str
                        or not _PARAMETER_NAME_RE.match(name)
                        or _unsafe_text(name)
                        or not judge(item)
                        for name, item in entries.items()):
                    return False
    return True


def _openapi_request_body_ok(value: Any) -> bool:
    if type(value) is not dict or not _openapi_keys_ok(
            value, ("description", "required", "content")):
        return False
    if "required" in value and type(value["required"]) is not bool:
        return False
    if "description" in value:
        text = value["description"]
        if type(text) is not str or len(text) > 4096 \
                or _unsafe_prose(text):
            return False
    return "content" in value and _openapi_media_content_ok(
        value["content"])


def _openapi_security_ok(value: Any) -> bool:
    """Judged security requirements: scheme names + scope lists."""
    if type(value) is not list or len(value) > 64:
        return False
    for entry in value:
        if type(entry) is not dict or len(entry) > 32:
            return False
        for name, scopes in entry.items():
            if type(name) is not str or len(name) > 128 \
                    or not _PARAMETER_NAME_RE.match(name) \
                    or _unsafe_text(name):
                return False
            if type(scopes) is not list or len(scopes) > 64 or any(
                    type(scope) is not str or len(scope) > 256
                    or _unsafe_text(scope) or _filler_text(scope)
                    for scope in scopes):
                return False
            seen_scopes = set()
            for scope in scopes:
                identity = squashed_key(_decoded_text(scope))
                if identity in seen_scopes:
                    return False
                seen_scopes.add(identity)
    return True


def _openapi_external_docs_ok(value: Any) -> bool:
    return type(value) is dict and _openapi_keys_ok(
        value, ("description", "url")) and _openapi_url_ok(
        value.get("url")) and (
        "description" not in value
        or (type(value["description"]) is str
            and len(value["description"]) <= 4096
            and not _unsafe_prose(value["description"])))


def _openapi_parameters_ok(value: Any) -> bool:
    """Judged parameter list (path-item or operation level).

    Entries used to be shape-only dicts: a secret-shaped name, a
    duplicate (name, in) pair, ``in: body`` and ``required:
    "false"`` all rode spec acceptance (openapi-check 20261228).
    """
    if type(value) is not list or len(value) > 256:
        return False
    seen = set()
    for entry in value:
        if type(entry) is not dict:
            return False
        # $ref (unresolved here), shadow spellings and any other
        # key would silently lose the parameter; x- values judged.
        if not _openapi_keys_ok(entry, _OPENAPI_PARAMETER_KEYS):
            return False
        name = entry.get("name")
        where = entry.get("in")
        if type(name) is not str or len(name) > 128 \
                or not _PARAMETER_NAME_RE.match(name) \
                or _unsafe_text(name):
            return False
        if where not in ("query", "header", "path", "cookie"):
            return False
        required = entry.get("required", False)
        if type(required) is not bool:
            return False
        if where == "path" and required is not True:
            return False
        for flag in ("deprecated", "explode", "allowEmptyValue",
                     "allowReserved"):
            if flag in entry and type(entry[flag]) is not bool:
                return False
        if "description" in entry:
            text = entry["description"]
            if type(text) is not str or len(text) > 4096 \
                    or _unsafe_prose(text):
                return False
        if "schema" in entry \
                and json_schema_or_none(entry["schema"]) is None:
            return False
        # Present-field garbage rode acceptance (openapi-check-b):
        # style enum, secret example, garbage content, and schema
        # beside content (mutually exclusive in OpenAPI).
        if "style" in entry and entry["style"] not in (
                "matrix", "label", "form", "simple",
                "spaceDelimited", "pipeDelimited", "deepObject"):
            return False
        if "example" in entry and not _openapi_data_ok(entry["example"]):
            return False
        if "examples" in entry and not _openapi_examples_ok(
                entry["examples"]):
            return False
        if "content" in entry and (
                "schema" in entry
                or not _openapi_media_content_ok(
                    entry["content"], single=True)):
            return False
        identity = (squashed_key(name), where)
        if identity in seen:
            return False
        seen.add(identity)
    return True


def _openapi_servers_ok(value: Any) -> bool:
    """Judged server list: garbage/secret URLs never ride.

    A localhost http server is the real contract's own entry and
    keeps; ``javascript:``/space/secret-shaped URLs are garbage
    declarations (openapi-check 20261228).  Template variables
    were unjudged: a secret default, an undeclared ``{host}``,
    an encoded host and an out-of-range port rode acceptance
    (openapi-check-b 20261228).
    """
    if type(value) is not list or len(value) > 64:
        return False
    for entry in value:
        if type(entry) is not dict or not _openapi_keys_ok(
                entry, ("url", "description", "variables")):
            return False
        url = entry.get("url")
        if not _openapi_url_ok(url):
            return False
        if "description" in entry:
            text = entry["description"]
            if type(text) is not str or len(text) > 4096 \
                    or _unsafe_prose(text):
                return False
        used = set(re.findall(r"\{([A-Za-z0-9_]+)\}", url))
        variables = entry.get("variables", {})
        if type(variables) is not dict or set(variables) != used:
            return False
        for name, variable in variables.items():
            if type(variable) is not dict or not _openapi_keys_ok(
                    variable, ("default", "enum", "description")):
                return False
            default = variable.get("default")
            if type(default) is not str or not default \
                    or len(default) > 512 or _unsafe_text(default) \
                    or any(ch in default for ch in ' \t"\\<>`|^/@'):
                return False
            if "enum" in variable:
                enum = variable["enum"]
                if type(enum) is not list or not enum \
                        or len(enum) > 64 or any(
                            type(item) is not str or not item
                            or len(item) > 512
                            or _unsafe_text(item) for item in enum) \
                        or default not in enum:
                    return False
            if "description" in variable:
                text = variable["description"]
                if type(text) is not str or len(text) > 4096 \
                        or _unsafe_prose(text):
                    return False
    return True


def _openapi_operation_ok(value: Dict[str, Any],
                          _callbacks: bool = True) -> Optional[str]:
    """Judged operationId ("" when absent), else None.

    Shadow operation keys beside the exact key were silently
    dropped, operation summary split-secret / parameters garbage
    / ``deprecated: "false"`` were unjudged, and garbage
    operationId shapes (space/edge/wrapped/injection/unicode)
    were mangled silently into the generated TS name
    (openapi-check 20261228).
    """
    if not _openapi_keys_ok(value, _OPENAPI_OPERATION_KEYS):
        return None
    operation_id = value.get("operationId", "")
    if operation_id is None:
        operation_id = ""
    if type(operation_id) is not str or len(operation_id) > 512 \
            or _operation_id_unsafe(operation_id) \
            or (operation_id
                and not _OPERATION_ID_RE.match(operation_id)):
        return None
    if "summary" in value:
        text = value["summary"]
        if type(text) is not str or len(text) > 4096 \
                or _unsafe_text(text):
            return None
    if "description" in value:
        text = value["description"]
        if type(text) is not str or len(text) > 16384 \
                or _unsafe_prose(text):
            return None
    if "deprecated" in value and type(value["deprecated"]) is not bool:
        return None
    if "tags" in value:
        tags = value["tags"]
        if type(tags) is not list or len(tags) > 64 or any(
                type(tag) is not str or not tag or len(tag) > 128
                or _unsafe_text(tag) for tag in tags):
            return None
        # Shadow spellings are one tag (openapi-check-b); exact
        # duplicates are the real contract's own shape and keep.
        seen_tags = {}
        for tag in tags:
            squashed = squashed_key(tag)
            if squashed in seen_tags and seen_tags[squashed] != tag:
                return None
            seen_tags[squashed] = tag
    if "parameters" in value \
            and not _openapi_parameters_ok(value["parameters"]):
        return None
    if "servers" in value and not _openapi_servers_ok(value["servers"]):
        return None
    # Present-field garbage rode acceptance (openapi-check-b):
    # responses/requestBody/security/externalDocs/callbacks were
    # type-only.  Absent responses keeps: minimal judged specs
    # and the verify-script drift input use empty operations.
    if "responses" in value and not _openapi_responses_ok(
            value["responses"]):
        return None
    if "requestBody" in value and not _openapi_request_body_ok(
            value["requestBody"]):
        return None
    if "security" in value and not _openapi_security_ok(
            value["security"]):
        return None
    if "externalDocs" in value and not _openapi_external_docs_ok(
            value["externalDocs"]):
        return None
    if "callbacks" in value and (
            not _callbacks
            or not _openapi_callbacks_ok(value["callbacks"])):
        return None
    return operation_id


def _declared_path_params(parameters: Any) -> set:
    if type(parameters) is not list:
        return set()
    return {entry["name"] for entry in parameters
            if type(entry) is dict and entry.get("in") == "path"
            and type(entry.get("name")) is str}


def _openapi_path_item_ok(item: Any,
                          path: Optional[str] = None):
    """Judged path item -> {method: operationId}, else None.

    Webhook/component/callback path items were method-only, so
    a legit summary refused while garbage operations rode in
    components (openapi-check-c 20261228).  Template variables
    must reconcile with declared path parameters when both
    sides are present; a wholly undeclared template keeps
    (minimal judged specs / drift input, established shape).
    """
    if item is None:
        item = {}
    if type(item) is not dict:
        return None
    ops: Dict[str, str] = {}
    item_params = _declared_path_params(item.get("parameters"))
    template_vars = set(re.findall(r"\{([A-Za-z0-9_]+)\}", path)) \
        if path else set()
    for key, value in item.items():
        if type(key) is not str:
            return None
        if key in _OPENAPI_METHODS:
            if type(value) is not dict:
                return None
            operation_id = _openapi_operation_ok(value)
            if operation_id is None:
                return None
            if path is not None:
                declared = item_params | _declared_path_params(
                    value.get("parameters"))
                if declared and template_vars \
                        and declared != template_vars:
                    return None
            ops[key] = operation_id
        elif key in ("summary", "description"):
            if type(value) is not str or len(value) > 4096 \
                    or _unsafe_text(value):
                return None
        elif key == "parameters":
            if not _openapi_parameters_ok(value):
                return None
            if path is None and _declared_path_params(value):
                # No template to reconcile against here; the
                # declaration itself is still judged above.
                pass
        elif key == "servers":
            if not _openapi_servers_ok(value):
                return None
        elif key.startswith("x-"):
            if not _openapi_keys_ok({key: value}, ()):
                return None
        else:
            return None
    if path is not None and not ops and item_params \
            and template_vars and item_params != template_vars:
        return None
    return ops


def _openapi_callbacks_ok(callbacks: Any) -> bool:
    if type(callbacks) is not dict or len(callbacks) > 64:
        return False
    for name, expressions in callbacks.items():
        if type(name) is not str \
                or not _PARAMETER_NAME_RE.match(name) \
                or _unsafe_text(name) \
                or type(expressions) is not dict \
                or not expressions or len(expressions) > 64:
            return False
        for expression, item in expressions.items():
            if type(expression) is not str \
                    or len(expression) > 512 \
                    or _unsafe_text(expression) \
                    or _filler_text(expression) \
                    or _openapi_path_item_ok(item) is None:
                return False
    return True


_OPENAPI_TOP_KEYS = ("openapi", "info", "paths", "components",
                     "security", "servers", "tags", "externalDocs",
                     "webhooks", "jsonSchemaDialects")
_OPENAPI_COMPONENT_KEYS = (
    "schemas", "responses", "parameters", "examples",
    "requestBodies", "headers", "securitySchemes", "links",
    "callbacks", "pathItems")


def _openapi_security_scheme_ok(entry: Any) -> bool:
    """Judged security scheme body (openapi-check-c 20261228).

    Only ``type`` was judged: a secret apiKey name, a garbage
    http scheme and oauth flows pointing at ``javascript:``
    with non-text scopes rode acceptance.
    """
    if type(entry) is not dict:
        return False
    kind = entry.get("type")
    if kind not in ("apiKey", "http", "oauth2",
                    "openIdConnect", "mutualTLS"):
        return False
    allowed = {
        "apiKey": ("type", "description", "name", "in"),
        "http": ("type", "description", "scheme", "bearerFormat"),
        "oauth2": ("type", "description", "flows"),
        "openIdConnect": ("type", "description", "openIdConnectUrl"),
        "mutualTLS": ("type", "description"),
    }[kind]
    if not _openapi_keys_ok(entry, allowed):
        return False
    if "description" in entry and (
            type(entry["description"]) is not str
            or len(entry["description"]) > 4096
            or _unsafe_prose(entry["description"])):
        return False
    if kind == "apiKey":
        name = entry.get("name")
        return type(name) is str and len(name) <= 128 \
            and bool(_PARAMETER_NAME_RE.match(name)) \
            and not _unsafe_text(name) \
            and entry.get("in") in ("query", "header", "cookie")
    if kind == "http":
        scheme = entry.get("scheme")
        if type(scheme) is not str or not re.match(
                r"[A-Za-z][A-Za-z0-9!#$&^_.+\-]*\Z", scheme) \
                or _unsafe_text(scheme):
            return False
        return "bearerFormat" not in entry or (
            type(entry["bearerFormat"]) is str
            and len(entry["bearerFormat"]) <= 256
            and not _unsafe_text(entry["bearerFormat"]))
    if kind == "openIdConnect":
        return _openapi_url_ok(entry.get("openIdConnectUrl"))
    if kind == "oauth2":
        flows = entry.get("flows")
        if type(flows) is not dict or not flows or len(flows) > 4 \
                or not _openapi_keys_ok(flows, (
                    "implicit", "password", "clientCredentials",
                    "authorizationCode")):
            return False
        for flow_name, flow in flows.items():
            if flow_name.startswith("x-"):
                continue
            if type(flow) is not dict or not _openapi_keys_ok(
                    flow, ("authorizationUrl", "tokenUrl",
                           "refreshUrl", "scopes")):
                return False
            if flow_name in ("implicit", "authorizationCode") \
                    and not _openapi_url_ok(
                        flow.get("authorizationUrl")):
                return False
            if flow_name != "implicit" and not _openapi_url_ok(
                    flow.get("tokenUrl")):
                return False
            if "refreshUrl" in flow and not _openapi_url_ok(
                    flow["refreshUrl"]):
                return False
            scopes = flow.get("scopes")
            if type(scopes) is not dict or len(scopes) > 256:
                return False
            for scope, text in scopes.items():
                if type(scope) is not str or not scope \
                        or len(scope) > 256 or _unsafe_text(scope) \
                        or _filler_text(scope) \
                        or type(text) is not str \
                        or len(text) > 4096 or _unsafe_prose(text):
                    return False
    return True


def _openapi_component_entry_ok(section: str, entry: Any) -> bool:
    """Judged component body per section (openapi-check-c).

    Component bodies were shape-only dicts: secret examples,
    garbage parameters/responses/headers/links/callbacks/
    pathItems and external schema refs rode acceptance.
    """
    if section == "schemas":
        return type(entry) is dict \
            and _openapi_schema_data_ok(entry)
    if section == "responses":
        return _openapi_responses_ok({"200": entry})
    if section == "parameters":
        return _openapi_parameters_ok([entry])
    if section == "examples":
        return _openapi_example_ok(entry)
    if section == "requestBodies":
        return _openapi_request_body_ok(entry)
    if section == "headers":
        return _openapi_header_ok(entry)
    if section == "links":
        return _openapi_link_ok(entry)
    if section == "callbacks":
        return _openapi_callbacks_ok({"callback": entry})
    if section == "pathItems":
        return _openapi_path_item_ok(entry) is not None
    if section == "securitySchemes":
        return _openapi_security_scheme_ok(entry)
    return False


def _openapi_top_ok(spec: Dict[str, Any]) -> bool:
    """Judged top-level fields beside paths.

    Top-level servers/info/tags/security/externalDocs/components
    were wholly unjudged and unknown top keys silently ignored
    (openapi-check-b 20261228).  Component schema bodies are
    shape-only: the real contract's password titles false-
    positive deep judgement, honestly not deep-judged here.
    """
    for key in spec:
        if type(key) is not str:
            return False
        if shadow_known_key(key, _OPENAPI_TOP_KEYS):
            return False
    if not _openapi_keys_ok(spec, _OPENAPI_TOP_KEYS):
        return False
    if "info" in spec:
        info = spec["info"]
        if type(info) is not dict or not _openapi_keys_ok(
                info, ("title", "summary", "description",
                       "termsOfService", "contact", "license",
                       "version")):
            return False
        for field in ("title", "version"):
            text = info.get(field)
            if type(text) is not str or not text or len(text) > 512 \
                    or _unsafe_text(text):
                return False
        if "description" in info:
            text = info["description"]
            if type(text) is not str or len(text) > 16384 \
                    or _unsafe_prose(text):
                return False
        if "summary" in info:
            text = info["summary"]
            if type(text) is not str or len(text) > 4096 \
                    or _unsafe_text(text) or _filler_text(text):
                return False
        if "termsOfService" in info and not _openapi_url_ok(
                info["termsOfService"]):
            return False
        if "contact" in info:
            contact = info["contact"]
            if type(contact) is not dict or not _openapi_keys_ok(
                    contact, ("name", "url", "email")):
                return False
            if "name" in contact and (
                    type(contact["name"]) is not str
                    or not contact["name"]
                    or len(contact["name"]) > 256
                    or _unsafe_text(contact["name"])
                    or _filler_text(contact["name"])):
                return False
            if "url" in contact and not _openapi_url_ok(contact["url"]):
                return False
            if "email" in contact and (
                    type(contact["email"]) is not str
                    or len(contact["email"]) > 254
                    or _unsafe_text(contact["email"])
                    or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+\Z",
                                    contact["email"])):
                return False
        if "license" in info:
            license_ = info["license"]
            if type(license_) is not dict or not _openapi_keys_ok(
                    license_, ("name", "identifier", "url")):
                return False
            name = license_.get("name")
            if type(name) is not str or not name or len(name) > 256 \
                    or _unsafe_text(name):
                return False
            if "identifier" in license_ and (
                    type(license_["identifier"]) is not str
                    or not re.match(
                        r"[A-Za-z0-9][A-Za-z0-9.\-+]*\Z",
                        license_["identifier"])
                    or _unsafe_text(license_["identifier"])):
                return False
            if "url" in license_ and not _openapi_url_ok(
                    license_["url"]):
                return False
    if "jsonSchemaDialects" in spec and not _openapi_url_ok(
            spec["jsonSchemaDialects"]):
        return False
    if "servers" in spec and not _openapi_servers_ok(spec["servers"]):
        return False
    if "security" in spec and not _openapi_security_ok(
            spec["security"]):
        return False
    if "externalDocs" in spec and not _openapi_external_docs_ok(
            spec["externalDocs"]):
        return False
    if "tags" in spec:
        tags = spec["tags"]
        if type(tags) is not list or len(tags) > 256:
            return False
        seen = set()
        for tag in tags:
            if type(tag) is not dict or not _openapi_keys_ok(
                    tag, ("name", "description", "externalDocs")):
                return False
            name = tag.get("name")
            if type(name) is not str or not name or len(name) > 128 \
                    or _unsafe_text(name):
                return False
            squashed = squashed_key(name)
            if squashed in seen:
                return False
            seen.add(squashed)
            if "description" in tag:
                text = tag["description"]
                if type(text) is not str or len(text) > 4096 \
                        or _unsafe_prose(text):
                    return False
            if "externalDocs" in tag and not _openapi_external_docs_ok(
                    tag["externalDocs"]):
                return False
    if "components" in spec:
        components = spec["components"]
        if type(components) is not dict or not _openapi_keys_ok(
                components, _OPENAPI_COMPONENT_KEYS):
            return False
        for section, entries in components.items():
            if section.startswith("x-"):
                continue
            if type(entries) is not dict or len(entries) > 4096:
                return False
            for name, entry in entries.items():
                if type(name) is not str or len(name) > 256 \
                        or not re.match(
                            r"[A-Za-z0-9_][A-Za-z0-9_.\-]*\Z", name) \
                        or _unsafe_text(name) \
                        or not _openapi_component_entry_ok(
                            section, entry):
                    return False
    if "webhooks" in spec:
        webhooks = spec["webhooks"]
        if type(webhooks) is not dict or len(webhooks) > 256:
            return False
        for name, item in webhooks.items():
            if type(name) is not str \
                    or not _PARAMETER_NAME_RE.match(name) \
                    or _unsafe_text(name) \
                    or _openapi_path_item_ok(item) is None:
                return False
    return True


def openapi_paths_or_none(spec: Any) -> Optional[Dict[str, Dict[str, str]]]:
    """Judged ``{path: {method: operationId}}`` from an OpenAPI spec.

    Non-mapping spec/paths/path-items, non-string path keys, garbage
    operations and container operationIds are refused (None) instead
    of crashing or str()-ifying into a generated client.  Exact
    types only, and secret-shaped/bidi/surrogate paths or ids never
    ride into the generated client.  Garbage path templates, unknown
    or uppercase method keys, unresolved ``$ref`` path items and
    duplicate operationIds are refused rather than silently dropped
    (a dropped operation reads as a smaller, valid contract).
    Version judgement is ``openapi_version_or_none``.
    """
    if type(spec) is not dict:
        return None
    # A shadow top-level spelling beside the exact key is a second
    # contract row silently ignored (openapi-check 20261228);
    # present top-level fields are judged (openapi-check-b).
    if not _openapi_top_ok(spec):
        return None
    paths = spec.get("paths")
    # An empty paths map is a fake-empty contract reading
    # available with zero operations, never a real contract.
    if type(paths) is not dict or not paths or len(paths) > 4096:
        return None
    out: Dict[str, Dict[str, str]] = {}
    seen_ids = set()
    seen_routes = set()
    for path, item in paths.items():
        if type(path) is not str or not path or len(path) > 2048 \
                or not _openapi_path_ok(path):
            return None
        ops = _openapi_path_item_ok(item, path)
        if ops is None:
            return None
        for key, operation_id in ops.items():
            route = (_canonical_openapi_path(path), key)
            if route in seen_routes:
                return None
            seen_routes.add(route)
            if operation_id:
                # Shadow spellings are one operation in the
                # generated client (getUser beside get-user).
                squashed = squashed_key(operation_id)
                if not squashed or squashed in seen_ids:
                    return None
                seen_ids.add(squashed)
        out[path] = ops
    return out
