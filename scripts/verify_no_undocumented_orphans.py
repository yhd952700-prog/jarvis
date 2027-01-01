#!/usr/bin/env python
"""Fail when a ``src/`` module becomes unreferenced without being acknowledged.

Why this exists
---------------
Every silent defect found in this repository so far shared one shape: a module
was **written but never called**.  ``src/distribution/msg_bus.py`` reported
success while dropping messages; ``MultiTierCache`` claimed three tiers and had
one; ``BatchCache.put_batch`` deadlocked on every call; ``Evaluator`` and
``generate_metrics()`` were orphans.  None of it could be caught by tests,
because nothing exercised the code.

An orphan is not automatically a bug -- some modules are libraries, some are
deliberately staged.  The problem is an orphan that **nobody decided about**.
This script turns that into a mechanical question:

    every zero-reference ``src/`` module must be listed in
    ``orphan-registry.yaml`` together with a reason.

Exit codes
----------
0  every orphan is acknowledged (or there are none), no stale entries
1  at least one unacknowledged orphan, or a stale registry entry (a module
   acknowledged but no longer an orphan -- remove it, the registry must
   not rot behind a warning nobody reads in CI logs)
2  the registry itself is malformed (unreadable / missing a reason /
   duplicate module / unknown classification / non-``src.`` module name)

Limitations, stated honestly
----------------------------
* Reachability is decided by a **text heuristic** (dotted path, import
  statement, or quoted dotted path), not by an import graph.  It can miss
  exotic dynamic loading, which is precisely why the registry exists: the
  script forces a *human decision* rather than pretending to be
  omniscient.
* "Referenced by tests only" is reported but **not** gated on.  It is a signal
  worth seeing, not a pass/fail contract.
"""
from __future__ import annotations

import argparse
import ast
import io
import pathlib
import re
import sys
import tokenize

# --- sys.path bootstrap ----------------------------------------------------
# tests/test_guardrail_scripts.py requires every scripts/verify_*.py to be
# runnable directly (`python scripts/foo.py` from the repository root), so
# `import src...` must resolve without PYTHONPATH being set.
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SKIP_DIR_PARTS = {
    "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
    ".git", ".mypy_cache", ".pytest_cache", "site-packages",
}
#: Directories whose contents count as "code that could import something".
# Every live code-bearing top-level directory.  This list used to name a
# deleted ``apps/`` tree while missing ``plugins/``, ``config/``,
# ``.github/`` and friends, so a module referenced only from a plugin, a
# workflow, or the production config was misread as an orphan (orphan
# cluster29).  ``skills/``/``docs/``/screenshot trees stay out on purpose:
# a catalogue or prose mention is not a call site.
SCAN_DIRS = ("src", "tests", "scripts", "Jarvis-O", "config", "configs",
             "alembic", "packaging", "installer", ".github", "plugins",
             "examples", "solutions", "eap", "frontend", "sdk", "sidecar",
             "infra", "oss-ecosystem", "spikes", "fuzz", "skill_packages",
             # Live code-bearing trees cluster29 still missed (orphan
             # cluster30): the shipped ui2 frontends, the release-lock
             # tooling (32 .py + installer .iss), go-engine, signing,
             # compliance manifests, fuzz/semgrep configs.  A module
             # referenced only from one of these was misread as an orphan.
             "compliance", "ui2-clean", "ui2-workbench", "go-engine",
             "signing", "release-lock", ".clusterfuzzlite", ".semgrep")
#: Only these extensions are treated as part of the reference corpus.  Docs are
#: deliberately excluded: a mention in prose is not a call site.  ``.txt``
#: stays out too (licences / requirements / shard lists are not call sites).
#: Every other shipped-code suffix counts (orphan cluster30): the 687
#: vendored ``.mts`` runtime files and the SDK languages
#: (java/swift/cs/php/go/kt/rb/rs) were invisible to the corpus, as were
#: installer scripts (.iss/.nsi), web assets and service units.
SCAN_SUFFIXES = {".py", ".yml", ".yaml", ".json", ".toml", ".cfg", ".ini",
                 ".sh", ".ps1", ".bat", ".js", ".ts", ".tsx", ".mjs", ".cjs",
                 ".mts", ".java", ".swift", ".cs", ".php", ".go", ".kt",
                 ".rb", ".rs", ".kts", ".xml", ".sql", ".nsi", ".iss",
                 ".conf", ".gemspec", ".csproj", ".mako", ".jsonl", ".c",
                 ".h", ".mod", ".html", ".css", ".scss", ".vue", ".svelte",
                 ".service", ".properties", ".gradle", ".proto", ".graphql",
                 ".tf", ".hcl", ".webmanifest"}
#: Extensionless build files inside scanned dirs name entry points too
#: (``.clusterfuzzlite/Dockerfile`` was invisible before cluster30).
SCAN_NAMES = {"Makefile", "Dockerfile"}
#: Root files that can name a module as an entry point.  Root registries
#: (``orphan-registry.yaml`` and friends) are deliberately absent: their
#: history comments mention dead modules and would mask real orphans.
ROOT_CORPUS_SUFFIXES = {".py", ".toml", ".sh", ".ps1", ".bat", ".cfg", ".ini"}
ROOT_CORPUS_NAMES = {"Makefile", "Dockerfile", ".env.example"}
DEFAULT_REGISTRY = REPO_ROOT / "orphan-registry.yaml"
#: The classification vocabulary documented in the registry header.
CLASSIFICATIONS = frozenset({
    "superseded-duplicate", "endpoint-not-mounted", "library-staged",
    "legacy-not-wired", "tooling", "infra-artifact",
})
_MODULE_RE = re.compile(r"src(?:\.[A-Za-z_]\w*)+")
#: A string literal that is exactly a module reference (dotted path,
#: ``module:attr`` entry point, or ``src/.../mod.py`` file path) is a
#: dynamic-loading name, not prose (orphan cluster35).
_EXACT_MODULE_STRING_RE = re.compile(
    r"src(?:\.[A-Za-z_]\w*)+(?::[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)?"
    r"|src(?:/[A-Za-z_]\w*)+(?:/__init__)?\.py"
)


def module_name(path: pathlib.Path, root: pathlib.Path) -> str:
    """Dotted module name for ``path``, stripping a trailing ``__init__``."""
    parts = list(path.relative_to(root).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def iter_modules(root: pathlib.Path):
    """Yield ``(module_name, path)`` for every module under ``src/``."""
    src = root / "src"
    if not src.is_dir():
        return
    for path in sorted(src.rglob("*.py")):
        if SKIP_DIR_PARTS & set(path.parts):
            continue
        name = module_name(path, root)
        if name and name != "src":
            yield name, path


def _strip_comment_lines(path: pathlib.Path, text: str) -> str:
    """Drop full-line comments: a mention in prose is not a call site.

    A dead module named only in a comment (``# formerly src.common.dead``,
    489 such lines in the py corpus at cluster32) counted as referenced
    and masked the orphan -- the same reason root registries stay out
    of the corpus.  Only lines whose first non-space character opens a
    comment are dropped, so code with a trailing comment keeps its
    reference; ``;`` opens a comment only in ini-style files, where a
    leading ``;`` is never code.
    """
    markers = ("#", ";") if path.suffix in {".ini", ".cfg", ".conf"} else ("#",)
    return "\n".join(
        line for line in text.splitlines()
        if not line.lstrip().startswith(markers)
    )


def _strip_py_prose(text: str) -> str:
    """Blank Python comments and docstrings: prose is not a call site.

    Cluster32 dropped full-line comments, but a trailing comment
    (``x = 1  # formerly src.common.dead``), a docstring mention and
    a prose string literal (cluster35) still counted as references
    and masked a dead module -- the same prose shape, one level in.
    Only comments/docstrings/prose strings are blanked:
    a quoted dotted path in real code (``import_module("src.x")``)
    stays, because dynamic loading names modules that way.  Measured
    2026-12-31 over the integration tree (2170 modules, 9647 corpus
    files): zero modules relied on a trailing-comment/docstring
    mention alone, so blanking prose exposes no false orphans.
    A file that does not tokenize/parse keeps its text (fail open to
    the old behaviour) rather than vanishing from the corpus.
    """
    if "src." not in text and "src/" not in text:
        return text
    spans = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                spans.append((tok.start, tok.end))
            elif tok.type == tokenize.STRING:
                # A prose string naming a dead module ("formerly
                # src.common.dead, removed in 2025") masked the orphan
                # the same way a comment did (orphan cluster35); only
                # a string that *is* a dotted path / file path / entry
                # point stays, because dynamic loading names modules
                # exactly that way.  Measured 2026-12-31 over the
                # integration tree (8032 py corpus files, 643 changed
                # by blanking): the one module losing its last dotted
                # mention is referenced by relative imports, so no
                # module relies on a prose string alone.
                try:
                    value = ast.literal_eval(tok.string)
                except (SyntaxError, ValueError):
                    continue
                if isinstance(value, bytes):
                    value = value.decode("utf-8", "replace")
                if not isinstance(value, str):
                    continue
                if "src." not in value and "src/" not in value:
                    continue
                if _EXACT_MODULE_STRING_RE.fullmatch(value.strip()):
                    continue
                spans.append((tok.start, tok.end))
            elif getattr(tokenize, "FSTRING_MIDDLE", None) is not None \
                    and tok.type == tokenize.FSTRING_MIDDLE:
                if "src." in tok.string or "src/" in tok.string:
                    spans.append((tok.start, tok.end))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return text
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return text
    if True:
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
                body = node.body
                if (body and isinstance(body[0], ast.Expr)
                        and isinstance(body[0].value, ast.Constant)
                        and isinstance(body[0].value.value, str)):
                    v = body[0].value
                    spans.append(((v.lineno, v.col_offset),
                                  (v.end_lineno, v.end_col_offset)))
    if not spans:
        return text
    chars = [list(line) for line in text.splitlines(True)]
    for (sl, sc), (el, ec) in spans:
        for ln in range(sl, el + 1):
            if ln - 1 >= len(chars):
                continue
            row = chars[ln - 1]
            a = sc if ln == sl else 0
            b = ec if ln == el else len(row)
            for i in range(a, min(b, len(row))):
                if row[i] != "\n":
                    row[i] = " "
    return "".join("".join(row) for row in chars)


#: Comment syntax by corpus suffix family (orphan cluster34).
#: ``#`` trailing comments: YAML/TOML/shell/config prose.
_HASH_SUFFIXES = {".yml", ".yaml", ".toml", ".sh", ".ps1", ".conf", ".cfg",
                  ".ini", ".properties", ".service", ".graphql", ".rb",
                  ".gemspec", ".tf", ".hcl", ".php"}
#: ``//`` line + ``/* */`` block comments: the C-family / JS / Go /
#: Rust / Kotlin / Swift / PHP / proto / gradle / terraform trees.
_SLASH_SUFFIXES = {".ts", ".tsx", ".js", ".mjs", ".cjs", ".mts", ".java",
                   ".swift", ".cs", ".php", ".go", ".kt", ".kts", ".rs",
                   ".c", ".h", ".scss", ".proto", ".gradle", ".tf", ".hcl",
                   ".mod", ".vue", ".svelte"}
#: ``<!-- -->`` markup comments.
_HTML_SUFFIXES = {".html", ".xml", ".vue", ".svelte", ".csproj", ".mako"}


def _strip_block_comments(text: str, opener: str, closer: str) -> str:
    """Blank ``opener ... closer`` spans, keeping newlines."""
    out, i = [], 0
    while True:
        j = text.find(opener, i)
        if j < 0:
            out.append(text[i:])
            return "".join(out)
        if opener == "/*" and j > 0 and (text[j - 1].isalnum()
                                         or text[j - 1] in "_.\"'`*"):
            out.append(text[i:j + 2])
            i = j + 2
            continue
        k = text.find(closer, j + len(opener))
        if k < 0:
            k = len(text) - len(closer)
        out.append(text[i:j])
        out.append("".join(
            "\n" if ch == "\n" else " "
            for ch in text[j:k + len(closer)]))
        i = k + len(closer)


def _strip_trailing_hash(line: str) -> str:
    """Cut a `` # comment`` tail, honouring single/double quotes."""
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and i > 0 and line[i - 1] in " \t":
            return line[:i]
    return line


#: Quoted strings in non-Python corpus files (orphan cluster36).
_QUOTED_STRING_RE = re.compile(
    r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`',
    re.S,
)
#: A quoted string that *runs* a module is a call site, not prose:
#: ``"python -m src.common.live"``, ``"python -c 'from src.x import
#: y'"`` and ``"gunicorn src.common.live:app"`` entry points.
_COMMAND_STRING_RE = re.compile(
    r"\b(?:from|import)\s+src\.|"
    r"-m\s+src\.|"
    r"(?<![\w.])src(?:\.[A-Za-z_]\w*)+:[A-Za-z_]\w*"
)


def _blank_quoted_prose(text: str) -> str:
    """Blank quoted prose strings naming a module (orphan cluster36).

    Cluster35 blanked Python prose strings, but the same sentence in
    the rest of the corpus still counted: a JS ``"formerly
    src.common.dead, removed"``, a JSON/YAML notes value, an HTML
    ``title=`` or CSS ``content:`` string all masked a dead module --
    the compliance SBOM alone carries over a thousand such prose
    mentions.  Only a string that *is* a dotted path / file path /
    entry point, or that runs a module (``-m`` / import / entry
    point), stays.  Measured 2026-12-31 over the integration tree
    (2170 modules, 9681 corpus files): 77 non-Python files change
    under blanking and zero modules lose their last production
    reference, so blanking prose exposes no false orphans.
    Unquoted plain-scalar prose (``notes: formerly src.common.dead``)
    is blanked separately by :func:`_blank_plain_scalar_prose`
    (orphan cluster37).
    """
    def repl(match: re.Match) -> str:
        s = match.group(0)
        inner = s[1:-1]
        if "src." not in inner and "src/" not in inner:
            return s
        if _EXACT_MODULE_STRING_RE.fullmatch(inner.strip()):
            return s
        if _COMMAND_STRING_RE.search(inner):
            return s
        return s[0] + "".join(
            "\n" if ch == "\n" else " " for ch in inner) + s[-1]

    return _QUOTED_STRING_RE.sub(repl, text)


#: Config suffixes whose values are plain scalars (orphan cluster37).
_CONFIG_SUFFIXES = {".yml", ".yaml", ".ini", ".cfg", ".conf",
                    ".properties", ".service"}
_PLAIN_TOKEN_RE = re.compile(
    r"(?<![\w.])src(?:\.[A-Za-z_]\w*)+(?::[A-Za-z_]\w*)?"
    r"|(?<![\w/])src(?:/[A-Za-z_]\w*)+(?:/__init__)?\.py"
)
#: First words that make a plain scalar a command line, not prose.
_COMMAND_HEADS = frozenset({
    "python", "python3", "py", "uv", "uvx", "uvicorn", "gunicorn",
    "hypercorn", "daphne", "celery", "pytest", "node", "deno", "bun",
    "bash", "sh", "zsh", "pwsh", "powershell", "cmd", "java", "go",
    "cargo", "make", "docker", "kubectl", "systemctl", "supervisord",
    "supervisorctl", "alembic", "flask", "django-admin", "dramatiq",
    "taskiq", "rq", "jarvis", "exec", "env", "xargs", "timeout", "cd",
    "export", "source", "set",
})
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _plain_token_is_reference(line: str, match: re.Match) -> bool:
    """True when a plain-scalar module token names a call site.

    Exact values (``class: src.x.Y``, ``- src.x``, flow items),
    ``-m`` / ``from ... import`` / value-initial ``import`` forms and
    command lines (executable head, a flag, an env assignment or a
    shell operator before the token) stay.  Anything else is a
    sentence that happens to name a module.
    """
    before = line[:match.start()]
    after = line[match.end():]
    if re.search(r"(?:^|[:=\-\[,{]\s*)$", before) \
            and re.match(r"\s*(?:$|[,}\]])", after):
        return True
    if re.search(r"(?:^|\s)-m\s+$", before):
        return True
    if re.search(r"\bfrom\s+$", before) \
            and re.match(r"\s+import\b", after):
        return True
    if re.search(r"(?:^|[:=(\[{;&|]\s*)import\s+$", before):
        return True
    value = re.match(r"\s*(?:-\s+)?[\w.\-()\[\]/]{1,60}[:=]\s*", line)
    start = value.end() if value else len(line) - len(line.lstrip(" -"))
    if match.start() < start:
        return True
    head = line[start:match.start()]
    if _CJK_RE.search(head) or ". " in head:
        return False
    words = head.split()
    if not words:
        # Token opens the value but is not the whole value: an
        # annotation follows (``- src/x.py (new)``), so it is prose.
        return False
    if any(w.startswith("-") and len(w) > 1 for w in words):
        return True
    if any("=" in w for w in words):
        return True
    if any(op in head for op in ("&&", "||", ";", "|")):
        return True
    first = words[0].strip("[{,")
    return "/" in first or first in _COMMAND_HEADS or first.endswith(
        (".py", ".sh", ".exe", ".bat", ".ps1", ".cmd"))


def _blank_plain_scalar_prose(text: str) -> str:
    """Blank unquoted config prose naming a module (orphan cluster37).

    Cluster36 blanked quoted prose, but the same sentence as a YAML
    plain scalar still counted: an alert ``description:`` block
    (``track_task_execution() in src/ai/goal_task_graph.py.``), an
    oss-ecosystem capability note (``- src/.../base.py (new)``) and a
    semgrep ``message:`` all masked whatever they named.  Only the
    module token is blanked, and only in config suffixes; quoted
    strings were already judged by :func:`_blank_quoted_prose`, so a
    token inside a surviving quoted span stays.  Measured
    2026-12-31 over the integration tree config corpus: 17 prose
    tokens blanked, 747 kept, and every module named by a blanked
    token is referenced from Python, so no false orphans.
    """
    out_lines = []
    for line in text.splitlines():
        if "src." not in line and "src/" not in line:
            out_lines.append(line)
            continue
        spans = [(q.start(), q.end())
                 for q in _QUOTED_STRING_RE.finditer(line)]
        chars = list(line)
        for match in _PLAIN_TOKEN_RE.finditer(line):
            if any(a <= match.start() < b for a, b in spans):
                continue
            if _plain_token_is_reference(line, match):
                continue
            for i in range(match.start(), match.end()):
                chars[i] = " "
        out_lines.append("".join(chars))
    return "\n".join(out_lines)


def _strip_nonpy_prose(path: pathlib.Path, text: str) -> str:
    """Blank non-Python comments: prose is not a call site.

    Cluster32/33 blanked Python comments and docstrings, but the
    same prose in the rest of the corpus still counted: a trailing
    ``# formerly src.common.dead`` in YAML/TOML/shell, a ``//`` header
    in the sidecar TypeScript (``// Production caller:
    src/ai/budget.py``), ``/* */`` / ``<!-- -->`` blocks, ``;``
    installer comments and batch ``REM`` lines all masked a dead
    module.  Only comment spans are blanked -- quoted dotted paths
    and entry-point declarations stay.  Measured 2026-12-31 over
    the integration tree: of the modules named in non-Python corpus
    files, 13 were named only inside comments and none of those 13
    is an existing module relying on the mention alone (12 are
    referenced from Python, one names a deleted module), so
    blanking prose exposes no false orphans on the current tree.
    """
    if "src." not in text and "src/" not in text:
        return text
    suffix = path.suffix
    if suffix in _SLASH_SUFFIXES or suffix in {".css", ".sql", ".nsi",
                                               ".iss"}:
        text = _strip_block_comments(text, "/*", "*/")
    if suffix in _HTML_SUFFIXES:
        text = _strip_block_comments(text, "<!--", "-->")
    if suffix == ".ps1":
        text = _strip_block_comments(text, "<#", "#>")
    lines = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if suffix in _HASH_SUFFIXES or path.name in {
                "Makefile", "Dockerfile", ".env.example"}:
            line = _strip_trailing_hash(line)
        if suffix in _SLASH_SUFFIXES or suffix in {".nsi", ".iss"}:
            # ``//`` only where a comment can start: not in
            # ``https://`` or a protocol-relative ``"//cdn"`` string.
            for match in re.finditer(r"//", line):
                j = match.start()
                if j == 0 or line[j - 1] in " \t;{}()":
                    line = line[:j]
                    break
        if suffix == ".sql":
            j = line.find("--")
            if j == 0 or (j > 0 and line[j - 1] in " \t"):
                line = line[:j]
        if suffix in {".nsi", ".iss", ".ini", ".cfg", ".conf"}:
            if stripped.startswith(";"):
                line = ""
            elif suffix in {".ini", ".cfg", ".conf"}:
                j = line.find(" ;")
                if j > 0:
                    line = line[:j]
        if suffix == ".bat" and re.match(r"\s*(rem\b|::)", line, re.I):
            line = ""
        lines.append(line)
    text = _blank_quoted_prose("\n".join(lines))
    if suffix in _CONFIG_SUFFIXES:
        text = _blank_plain_scalar_prose(text)
    return text


def _corpus_text(path: pathlib.Path, text: str) -> str:
    text = _strip_comment_lines(path, text)
    if path.suffix == ".py":
        text = _strip_py_prose(text)
    else:
        text = _strip_nonpy_prose(path, text)
    return text


def read_corpus(root: pathlib.Path):
    """Return ``[(path, text)]`` for every file that could reference a module."""
    corpus = []
    # Root-level modules (e.g. error_types.py) are production call
    # sites too; scanning only subdirectories misread a module
    # imported solely from the repo root as an orphan.  The same
    # holds for root entry-point declarations: pyproject.toml
    # ``[project.scripts]``, docker-compose ``command:`` lines, shell
    # launchers, the Makefile and the Dockerfile all name modules by
    # dotted path.  Root data/registry files (openapi.yaml,
    # orphan-registry.yaml) are not call sites and stay out.
    if root.is_dir():
        for path in sorted(root.iterdir()):
            if path.is_file() and (
                path.suffix in ROOT_CORPUS_SUFFIXES
                or path.name in ROOT_CORPUS_NAMES
                or (path.name.startswith("docker-compose")
                    and path.suffix in {".yml", ".yaml"})
            ):
                try:
                    corpus.append(
                        (path, _corpus_text(
                            path, path.read_text(
                                encoding="utf-8", errors="replace"))))
                except OSError:
                    continue
    for d in SCAN_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or (
                path.suffix not in SCAN_SUFFIXES and path.name not in SCAN_NAMES
            ):
                continue
            if SKIP_DIR_PARTS & set(path.parts):
                continue
            try:
                corpus.append((path, _corpus_text(
                    path, path.read_text(encoding="utf-8", errors="replace"))))
            except OSError:
                continue
    return corpus


def build_reference_index(corpus, targets, wanted):
    """One-pass ``module -> referencing paths`` index.

    classify() used to regex-scan the whole corpus once per
    module (modules x corpus), which timed out at 300s on the
    real tree (ci40266). The index preserves its exact
    reference shapes: a dotted token references itself and
    every dotted prefix (``src.ai.live`` references
    ``src.ai``), a ``src/ai/live.py`` / ``.../__init__.py``
    path references exactly that module, and import targets
    reference exactly themselves.
    """
    roots = {name.split(".", 1)[0] for name in wanted}
    root_alt = "|".join(
        re.escape(r) for r in sorted(roots, key=len, reverse=True))
    dotted_re = re.compile(
        rf"(?<![\w.])((?:{root_alt})(?:\.[A-Za-z_]\w*)*)")
    path_re = re.compile(
        rf"(?<![\w/])((?:{root_alt})(?:/[A-Za-z_]\w*)+)"
        r"(?:/__init__)?\.py(?!\w)")
    index: dict[str, set] = {}
    for path, text in corpus:
        for match in dotted_re.finditer(text):
            token = match.group(1)
            parts = token.split(".")
            for cut in range(1, len(parts) + 1):
                name = ".".join(parts[:cut])
                if name in wanted:
                    index.setdefault(name, set()).add(path)
        for match in path_re.finditer(text):
            name = match.group(1).replace("/", ".")
            if name.endswith(".__init__"):
                name = name[: -len(".__init__")]
            if name in wanted:
                index.setdefault(name, set()).add(path)
        for name in (targets or {}).get(path, ()):
            if name in wanted:
                index.setdefault(name, set()).add(path)
    return index


def classify(mod: str, self_path: pathlib.Path, corpus, root: pathlib.Path, targets=None, index=None) -> str:
    """Return ``"prod"``, ``"tests"`` or ``"none"`` for ``mod``'s reachability."""
    short = mod.rsplit(".", 1)[-1]
    if short == "__main__":
        # ``python -m pkg`` entry point: invoked by name, not imported.
        # Every package has one, so the short-name heuristic below would
        # also "reference" all of them from any single ``__main__`` import.
        return "prod"
    if index is not None:
        seen_tests_only = False
        for path in index.get(mod, ()):
            if path == self_path:
                continue
            try:
                is_test = "tests" in path.relative_to(root).parts
            except ValueError:
                is_test = False
            if not is_test:
                return "prod"
            seen_tests_only = True
        return "tests" if seen_tests_only else "none"
    # Word-boundary the dotted name: a bare substring search counted
    # ``src.ai.enoch_extra`` / ``src.ai.enoch2`` as references to a dead
    # ``src.ai.enoch`` (orphan cluster29, same masking shape as the
    # cluster27 short-name collision).  A trailing ``.submodule`` still
    # counts -- referencing ``src.ai.live`` references package ``src.ai``
    # -- as does the ``src/ai/live.py`` path form workflows use.
    dotted_re = re.compile(rf"(?<![\w.]){re.escape(mod)}(?!\w)")
    path_re = re.compile(
        rf"(?<![\w/]){re.escape(mod.replace('.', '/'))}(?:/__init__)?\.py(?!\w)"
    )
    # No short-name heuristic (orphan cluster31): the old
    # ``(?:from|import)\s+[\w\.]*\b<leaf>\b`` search trusted a unique
    # leaf name anywhere after ``from``/``import``, so an attribute
    # import (``from other import counter_value``), another package's
    # same-named submodule (``import other.counter_value``) or a bare
    # stdlib import (``import calendar``) masked a dead
    # ``src.common.counter_value`` -- the cluster27 collision shape,
    # one level up (unique among src/ is not unique in the world).
    # Genuine parent-package imports are expanded exactly instead:
    # ``from src.common import thing, counter_value`` lands in
    # ``targets`` via :func:`import_targets`, second names and
    # parenthesised lists included (the short-name search missed
    # those).  Measured 2026-12-30 over the py corpus: zero modules
    # relied on the heuristic alone, so retiring it exposes no
    # false orphans on the current tree.
    quoted_re = re.compile(rf"[\"']{re.escape(mod)}[\"']")
    targets = targets or {}
    tests_dir = root / "tests"
    seen_tests_only = False
    for path, text in corpus:
        if path == self_path:
            continue
        hit = (
            dotted_re.search(text)
            or path_re.search(text)
            or quoted_re.search(text)
            or mod in targets.get(path, ())
        )
        if not hit:
            continue
        try:
            # Any ``tests`` component, not just the top-level tree:
            # ``release-lock/tests/...`` counted as production before
            # cluster32, so a module referenced only there read "prod"
            # instead of the test-only signal.
            is_test = tests_dir.name in path.relative_to(root).parts
        except ValueError:
            is_test = False
        if not is_test:
            return "prod"
        seen_tests_only = True
    return "tests" if seen_tests_only else "none"


#: from 导入：相对（``from . import x`` / ``from .. import x`` /
#: ``from .mod import x``）与绝对（``from src.common import x``）都展开，
#: 以及带括号的多行写法。原先只按 "import <名字>" 匹配文本，import 后面若是
#: ``paths, rescue`` 这种逗号列表，第二个名字就抓不到 —— ``src.selfupgrade.rescue``
#: 因此被误判成零引用；绝对父包导入的第二名同理（orphan cluster31）。
_FROM_IMPORT_RE = re.compile(
    r"^[ \t]*from[ \t]+(\.*)([\w\.]*)[ \t]+import[ \t]+(\([^)]*\)|[^\n]+)",
    re.MULTILINE,
)


def import_targets(path: pathlib.Path, text: str, root: pathlib.Path) -> set[str]:
    """把 from 导入展开成绝对点分名，供 :func:`classify` 精确比对。

    只做名字展开，不检查符号是否真的存在 —— 扫描器本来就是文本启发式，这里
    补的是"按文件自身所在包还原 `.`/`..` 的层级"这一层，避免再漏掉包内导入；
    绝对导入原样展开，``from other import counter_value`` 只产生
    ``other.counter_value``，冒充不了 ``src.common.counter_value``。
    """
    try:
        parts = list(path.relative_to(root).with_suffix("").parts)
    except ValueError:
        return set()
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    package = parts if path.name == "__init__.py" else parts[:-1]

    # Join backslash continuations first, or the name on the next line
    # is invisible to the line-shaped regex below.
    text = text.replace("\\\n", " ")
    targets: set[str] = set()
    for match in _FROM_IMPORT_RE.finditer(text):
        dots, suffix, names = match.group(1), match.group(2), match.group(3)
        if not dots:
            head = suffix
        else:
            up = len(dots) - 1
            base = package[: len(package) - up] if up else list(package)
            head = ".".join([*base, suffix] if suffix else list(base))
        if suffix:
            targets.add(head)
        # A trailing comment or ``;`` tail polluted the last name
        # (``from src.desktop import tray  # noqa: E402`` produced the
        # target ``src.desktop.tray  # noqa: E402``; 607 from-import
        # lines in the tree carry a comment, orphan cluster32), and a
        # comment inside a parenthesised list polluted the next name.
        # Import name lists contain no strings, so ``#``/``;`` can only
        # start a comment or end the statement.
        names = "\n".join(
            line.split("#", 1)[0].split(";", 1)[0]
            for line in names.splitlines()
        )
        for raw in names.strip().strip("()").split(","):
            name = raw.split(" as ")[0].strip().strip("()").strip()
            if not name or name == "*":
                continue
            targets.add(f"{head}.{name}" if head else name)
    return targets


def find_orphans(root: pathlib.Path):
    """Return ``(orphans, test_only)`` -- both as sorted lists of module names."""
    corpus = read_corpus(root)
    targets = {path: import_targets(path, text, root) for path, text in corpus}
    modules = list(iter_modules(root))
    index = build_reference_index(
        corpus, targets, {name for name, _path in modules})
    orphans, test_only = [], []
    for name, path in modules:
        verdict = classify(name, path, corpus, root, targets, index=index)
        if verdict == "none":
            orphans.append(name)
        elif verdict == "tests":
            test_only.append(name)
    return sorted(orphans), sorted(test_only)


def load_registry(registry_path: pathlib.Path):
    """Load acknowledgements: ``{module: {"reason": str, "classification": str}}``."""
    if not registry_path.is_file():
        return {}
    try:
        import yaml  # noqa: PLC0415 - optional at call time, required in CI
    except ImportError as exc:  # pragma: no cover - CI installs pyyaml
        raise SystemExit(f"ERROR: pyyaml is required to read {registry_path}: {exc}")
    try:
        data = yaml.safe_load(registry_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        # A malformed registry is a registry error (exit via
        # SystemExit with the reason), not a parser traceback nobody
        # can act on (orphan cluster35).
        raise SystemExit(f"ERROR: {registry_path} is not valid YAML: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(
            f"ERROR: {registry_path} must be a mapping with an "
            f"'acknowledged' list, got {type(data).__name__}."
        )
    entries = data.get("acknowledged") or []
    if not isinstance(entries, list):
        raise SystemExit("ERROR: orphan-registry.yaml 'acknowledged' must be a list")
    out = {}
    for item in entries:
        if not isinstance(item, dict) or not item.get("module"):
            raise SystemExit(f"ERROR: malformed registry entry: {item!r}")
        module = item["module"]
        # A typo'd or duplicated acknowledgement silently acknowledged
        # nothing (dict overwrite) or the wrong thing before cluster30.
        if not isinstance(module, str) or not _MODULE_RE.fullmatch(module):
            raise SystemExit(
                f"ERROR: registry module {module!r} is not a dotted src. "
                "module name; it can never match an orphan."
            )
        if module in out:
            raise SystemExit(
                f"ERROR: duplicate registry entry for {module}; one module, "
                "one decision."
            )
        classification = item.get("classification")
        if not isinstance(classification, str) \
                or classification not in CLASSIFICATIONS:
            raise SystemExit(
                f"ERROR: {module} classification {classification!r} is not "
                f"one of {sorted(CLASSIFICATIONS)} (the vocabulary the "
                "registry header documents)."
            )
        raw_reason = item.get("reason")
        reason = raw_reason.strip() if isinstance(raw_reason, str) else ""
        if not reason:
            raise SystemExit(
                f"ERROR: {module} has no 'reason'. An acknowledgement "
                "without a reason is not a decision."
            )
        out[module] = {"reason": reason, "classification": classification}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(REPO_ROOT), help="repository root")
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--list", action="store_true", help="report and always exit 0")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.root).resolve()
    if not root.is_dir() or not (root / "src").is_dir():
        # A typo'd --root scanned zero modules and printed OK
        # (orphan cluster35): an audit that audited nothing must
        # never read green.
        print(
            f"ERROR: {root} is not a repository root with a src/ "
            "tree; refusing to report an empty scan as OK.",
            file=sys.stderr,
        )
        return 2
    registry_path = pathlib.Path(args.registry)
    if not registry_path.is_absolute():
        registry_path = root / registry_path

    orphans, test_only = find_orphans(root)
    acknowledged = load_registry(registry_path)
    unacknowledged = [m for m in orphans if m not in acknowledged]
    stale = [m for m in acknowledged if m not in orphans]

    print(f"[orphan-audit] scanned {root}")
    print(f"[orphan-audit] zero-reference modules : {len(orphans)}")
    print(f"[orphan-audit] acknowledged           : {len(acknowledged)}")
    print(f"[orphan-audit] test-only reachable    : {len(test_only)}")

    if test_only:
        print("\n  test-only reachable (informational, not gated):")
        for m in test_only:
            print(f"    - {m}")

    if orphans:
        print("\n  zero-reference modules:")
        for m in orphans:
            mark = "ack" if m in acknowledged else "UNACKNOWLEDGED"
            note = acknowledged.get(m, {}).get("classification", "")
            print(f"    [{mark}] {m}" + (f"  ({note})" if note else ""))

    if stale:
        print(
            "\n  STALE: acknowledged but no longer an orphan -- remove these "
            "entries so the registry cannot rot:",
            file=sys.stderr,
        )
        for m in stale:
            print(f"    - {m}", file=sys.stderr)

    if args.list:
        # `--list` 是纯信息模式（argparse 声明的 "report and always exit 0"）：
        # 它只打印待人工核对的清单，不宣布"检查通过"。这里的 0 不是伪装通过。
        return 0

    if stale:
        # Warning-only stale entries rotted silently in CI logs nobody
        # reads (orphan cluster30); the registry header contract says a
        # re-referenced module must be removed, so enforce it.
        print(
            f"\nFAIL: {len(stale)} stale registry entr"
            f"{'y' if len(stale) == 1 else 'ies'} in orphan-registry.yaml. "
            "The module is referenced (or gone); remove the entry.",
            file=sys.stderr,
        )
        return 1

    if unacknowledged:
        print(
            f"\nFAIL: {len(unacknowledged)} src/ module(s) have zero references and "
            "are not acknowledged.\n"
            "Either wire them up, delete them, or add them to "
            "orphan-registry.yaml with a reason. Silently unused code is where "
            "this repository's 'reports success but does nothing' defects live.",
            file=sys.stderr,
        )
        return 1

    print("\nOK: every zero-reference module is acknowledged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
