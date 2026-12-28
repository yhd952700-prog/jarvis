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


def _alias_parts(parts):
    """Windows alias spellings name the same file on both sides."""
    return [
        part.split(":", 1)[0].rstrip(". ")
        if part not in (".", "..") else part
        for part in parts
    ]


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
    """
    if pat.startswith("!") or _EXTGLOB.search(pat):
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
    ancestors = ["/".join(parts[: i + 1]) for i in range(len(parts))]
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
        pat_parts = _resolve_dotdot(_alias_parts(pat.split("/")))
        if pat_parts is None or len(pat_parts) > _MAX_SEGMENTS:
            return True
        pat = "/".join(pat_parts)
        if not pat:
            continue
        if _malformed_pattern(pat):
            return True
        if wcmatch_glob is None:
            wcmatch_glob = _load_wcmatch_glob()
            flags = (
                wcmatch_glob.GLOBSTAR
                | wcmatch_glob.IGNORECASE
                | wcmatch_glob.DOTGLOB
            )
        if "/" not in pat and pat.startswith("*."):
            # 后缀式任意深度：任一路径段命中即保护。
            if any(
                wcmatch_glob.globmatch(part, pat, flags=flags) for part in parts
            ):
                return True
            continue
        if "/" not in pat:
            # 平名/单段 glob 锚定顶层段（祖先命中语义的顶层特例）。
            if wcmatch_glob.globmatch(parts[0], pat, flags=flags):
                return True
            continue
        if any(
            wcmatch_glob.globmatch(ancestor, pat, flags=flags)
            for ancestor in ancestors
        ):
            return True
        # ``data/**`` protects ``data`` itself, not only below it.
        if pat.endswith("/**") and any(
            wcmatch_glob.globmatch(ancestor, pat[:-3], flags=flags)
            for ancestor in ancestors
        ):
            return True
    return False
