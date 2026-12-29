"""受保护路径 glob 唯一权威（wcmatch）。

2026-12-19 全球扩展第十三批分片 A 真替换：此前两套手写实现语义不一致——
``src.upgrade.archive.is_protected`` 只认字面前缀 + ``*.pem`` 后缀
（``dat*`` / ``data/*.pem`` / ``secrets/**`` 配置 glob 静默无效、大小写
敏感致 Windows 上 ``DATA/`` / ``CERT.PEM`` 可绕过），
``src.upgrade.separation._protected`` 用 fnmatch 整串（``*`` 跨 ``/``，
``data/*.pem`` 误覆盖 ``data/a/b.pem``，且 ``dat*`` 在审计面覆盖
``data2/secret`` 而归档写入/陈旧清理并不保护）。两面现共用本单出口，
审计与执行同义。

wcmatch（MIT，随包锁 requirements.txt wcmatch==13.0.1、SBOM/清单在册，
此前仅 pycasbin 传递依赖、src 零 import）为唯一 glob 判定原语，
本模块只收紧到受保护路径契约：

* pathname 语义：``*`` / ``?`` / ``[...]`` 不跨 ``/``，``**`` 跨层；
* 祖先目录命中即保护（``data`` 覆盖 ``data/state.db``，
  ``data/*`` 覆盖 ``data/sub/x``）；
* ``*.pem`` 后缀式（无 ``/`` 且以 ``*.`` 开头）任意深度匹配任一路径段
  （保旧 archive ``endswith`` + separation fnmatch 的共同契约）；
* 无 ``/`` 的其余模式锚定顶层段（``data`` 不覆盖 ``src/data/x``，
  ``.env`` 不覆盖 ``config/.env``，保旧契约）；
* 大小写不敏感 fail-closed（Windows 文件系统大小写不敏感，
  POSIX 上至多多保护，绝不少保护）；点文件可被 ``*`` 匹配；
* 空模式跳过；空/``.`` 相对路径不命中。花括号不展开（字面量，
  保旧两套实现契约，不引入 brace 语义）。
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from .path_value import glob_pattern_or_none, glob_relpath_or_none

_MAX_SEGMENTS = 128
_MAX_PATTERNS = 1024
_DRIVE = re.compile(r"[A-Za-z]:")


class PathGlobUnavailable(RuntimeError):
    """wcmatch 未安装或不可用：受保护路径判定 fail-closed。

    wcmatch 是 pyproject 核心依赖，但缺包时网关必须能起、健康面
    降级列明（2026-12-21 审计 P0-2）；真正做受保护路径判定时
    抛此错误拒绝，绝不静默返回「不保护」。
    """


def _load_wcmatch_glob():
    try:
        from wcmatch import glob as wcmatch_glob
    except Exception as exc:  # noqa: BLE001 - 缺失即 fail-closed
        raise PathGlobUnavailable(
            f"wcmatch 未安装或不可用（{type(exc).__name__}: {exc}），"
            "受保护路径判定不可用"
        ) from exc
    return wcmatch_glob


def _normalise(text: str) -> str:
    # NFKC both sides (glob-check-c): fullwidth spellings and
    # fullwidth separators/metachars name the same file/pattern
    # as the canonical spelling; Zs folds to a plain space so
    # an NBSP-edged segment hits the Windows alias rule.
    text = unicodedata.normalize("NFKC", text.strip())
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text).replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.strip("/")


_RESERVED_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", "CLOCK$"}
    | {f"{kind}{n}" for kind in ("COM", "LPT") for n in range(1, 10)})


def _alias_parts(parts, *, pattern=False):
    """Windows alias spellings name the same file on both sides.

    match-check: a colon inside a pattern character class
    (``[[:alpha:]]``) is class syntax, not an ADS split --
    truncating there made POSIX classes read malformed.
    """
    out = []
    for part in parts:
        if part in (".", ".."):
            out.append(part)
        elif pattern and "[" in part:
            out.append(part.rstrip(". "))
        else:
            out.append(part.split(":", 1)[0].rstrip(". "))
    return out


def _reserved_alias_parts(parts):
    """Reserved device + extension names the bare device.

    ``con.txt`` / ``com1.txt`` are the CON/COM1 devices on
    Windows; the alias variant sits beside the original so
    extension patterns (``*.txt``) still match the original.
    """
    out = []
    for part in parts:
        stem, dot, _ext = part.partition(".")
        if dot and stem.upper() in _RESERVED_STEMS:
            out.append(stem)
        else:
            out.append(part)
    return out


_SHORT_NAME = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9_\-]{0,5})~[0-9]+(?:\.([A-Za-z0-9]{1,3}))?\Z")


def _short_name_hit(short_seg, other_seg):
    """8.3 short name may name the long segment (match-check).

    ``DATASE~1`` is ``data-secrets``, ``PROGRA~1`` is
    ``Program Files``, ``LONGFI~1.JPE`` is ``longfile.jpeg``:
    canonical long stem (alnum only) starts with the short
    stem and the long extension starts with the short one.
    """
    match = _SHORT_NAME.match(short_seg)
    if match is None or other_seg in ("*", "**"):
        return False
    short_stem = re.sub(r"[^A-Za-z0-9]", "", match.group(1)).upper()
    short_ext = (match.group(2) or "").upper()
    if any(ch in other_seg for ch in "*?["):
        prefix = re.split(r"[*?\[]", other_seg, maxsplit=1)[0]
        canon = re.sub(r"[^A-Za-z0-9]", "", prefix).upper()
        return bool(canon) and (
            short_stem.startswith(canon) or canon.startswith(short_stem))
    stem, dot, ext = other_seg.partition(".")
    canon = re.sub(r"[^A-Za-z0-9]", "", stem).upper()
    if len(canon) <= len(short_stem) or not canon.startswith(short_stem):
        return False
    if bool(short_ext) != bool(dot and ext):
        return False
    return not short_ext or ext.upper().startswith(short_ext)


_EXTGLOB = re.compile(r"[+@*?!]\(")


def _malformed_pattern(pat: str) -> bool:
    """Negation/extglob/malformed-class patterns read protected.

    glob-check-d: ``!data/**`` (gitignore-style negation),
    ``+(data)/**`` (extglob) and ``data/[a-`` / ``data/[]`` /
    ``data/[z-a]`` (malformed class) silently matched nothing,
    so a pattern written to protect read unprotected.  Garbage
    patterns fail closed like ``glob_pattern_or_none`` refusals.
    Valid class negation ``[!x]`` and ranges keep working;
    braces stay literal per the module contract.

    match-check: brace expansion (``*.{pem,key}``), partial
    globstar segments (``**.pem`` / ``**secret`` -- ``**`` is
    only special as a whole segment, so these silently match
    far less than written), collating/equivalence classes
    (``[[.ch.]]`` / ``[[=x=]]``), negated POSIX classes
    (``[[:^alpha:]]``) and class intersection (``[a-z&&[^x]]``)
    likewise silently matched nothing or far less; all read
    protected.  A single literal brace (``{x}``) keeps literal.
    """
    if pat.startswith("!") or _EXTGLOB.search(pat):
        return True
    if re.search(r"\{[^{}]*,[^{}]*\}|\{[^{}]*\.\.[^{}]*\}", pat):
        return True
    if any("**" in seg and seg != "**" for seg in pat.split("/")):
        return True
    if any(shape in pat for shape in ("[[.", "[[=", "[[:^", "&&[")):
        return True
    i = 0
    while i < len(pat):
        if pat[i] != "[":
            i += 1
            continue
        j = i + 1
        if j < len(pat) and pat[j] in "!^":
            j += 1
        if j < len(pat) and pat[j] == "]":
            j += 1  # literal ] as first member
        start = j
        while j < len(pat) and pat[j] != "]":
            j += 1
        if j >= len(pat) or j == start:
            return True  # unclosed / empty class
        body = pat[start:j]
        for k in range(1, len(body) - 1):
            if body[k] == "-" and ord(body[k - 1]) > ord(body[k + 1]):
                return True  # reversed range
        i = j + 1
    return False


def _resolve_dotdot(parts):
    """Lexically resolve ``..``; None when it escapes the root."""
    out = []
    for part in parts:
        if part == "..":
            if not out:
                return None
            out.pop()
        elif part not in ("", "."):
            out.append(part)
    return out


def protected_path_match(relpath: str, patterns: Iterable[str]) -> bool:
    """``relpath``（POSIX 相对路径）是否被任一受保护模式覆盖。"""
    judged_rel = glob_relpath_or_none(relpath)
    if judged_rel is None:
        return True  # garbage judgement reads protected
    stripped = judged_rel.strip()
    if stripped.startswith(("/", "\\", "~")) or _DRIVE.match(stripped):
        return True  # absolute/drive/UNC/tilde escapes the root
    rel = _normalise(judged_rel)
    if not rel or rel == ".":
        return False
    parts = _resolve_dotdot(_alias_parts(rel.split("/")))
    if parts is None or len(parts) > _MAX_SEGMENTS:
        return True  # escapes the root / unbounded: protected
    if not parts:
        return False
    if type(patterns) is str:
        patterns = [patterns]  # bare string is one pattern, not chars
    elif type(patterns) in (list, tuple, set, frozenset):
        patterns = list(patterns)
    else:
        return True
    if len(patterns) > _MAX_PATTERNS:
        return True
    alias_parts = _reserved_alias_parts(parts)
    all_parts = parts + [p for p in alias_parts if p not in parts]
    ancestors = ["/".join(parts[: i + 1]) for i in range(len(parts))]
    ancestors += ["/".join(alias_parts[: i + 1])
                  for i in range(len(alias_parts))
                  if "/".join(alias_parts[: i + 1]) not in ancestors]
    wcmatch_glob = None
    flags = 0
    for pattern in patterns:
        judged_pat = glob_pattern_or_none(pattern)
        if judged_pat is None:
            return True  # garbage pattern reads protected
        if _DRIVE.match(judged_pat.strip()):
            return True
        pat = _normalise(judged_pat)
        if not pat:
            continue
        pat_parts = _resolve_dotdot(
            _alias_parts(pat.split("/"), pattern=True))
        if pat_parts is None or len(pat_parts) > _MAX_SEGMENTS:
            return True
        pat = "/".join(pat_parts)
        if not pat:
            continue
        if _malformed_pattern(pat):
            return True
        # Backslash inside a class is an escape the separator
        # normalisation destroys (``[\]]`` -> ``[/]]`` matches
        # nothing); fail closed (match-check).
        if re.search(r"\[[^\]]*\\", judged_pat):
            return True
        # 8.3 short name on either side may name the other
        # side's long segment (match-check).
        if any(_short_name_hit(seg, pat_seg)
               for seg in parts for pat_seg in pat_parts) or any(
                _short_name_hit(pat_seg, seg)
                for seg in parts for pat_seg in pat_parts):
            return True
        pat_variants = [pat]
        alias_pat = "/".join(_reserved_alias_parts(pat_parts))
        if alias_pat != pat:
            pat_variants.append(alias_pat)
        if wcmatch_glob is None:
            wcmatch_glob = _load_wcmatch_glob()
            flags = (
                wcmatch_glob.GLOBSTAR
                | wcmatch_glob.IGNORECASE
                | wcmatch_glob.DOTGLOB
            )
        for variant in pat_variants:
            if "/" not in variant and variant.startswith("*."):
                # 后缀式任意深度：任一路径段命中即保护。
                if any(wcmatch_glob.globmatch(part, variant, flags=flags)
                       for part in all_parts):
                    return True
                continue
            if "/" not in variant:
                # 平名/单段 glob 锚定顶层段（祖先命中语义的顶层特例）。
                if any(wcmatch_glob.globmatch(top, variant, flags=flags)
                       for top in {parts[0], alias_parts[0]}):
                    return True
                continue
            if any(wcmatch_glob.globmatch(ancestor, variant, flags=flags)
                   for ancestor in ancestors):
                return True
            # ``data/**`` protects ``data`` itself, not only below
            # it; repeated tails (``data/**/**``) likewise
            # (match-check).
            base = variant
            while base.endswith("/**"):
                base = base[:-3]
            if base != variant and base and any(
                    wcmatch_glob.globmatch(ancestor, base, flags=flags)
                    for ancestor in ancestors):
                return True
    return False
