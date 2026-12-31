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
  exotic dynamic loading and can be fooled by generic short names, which is
  precisely why the registry exists: the script forces a *human decision*
  rather than pretending to be omniscient.
* "Referenced by tests only" is reported but **not** gated on.  It is a signal
  worth seeing, not a pass/fail contract.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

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
                        (path, path.read_text(
                            encoding="utf-8", errors="replace")))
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
                corpus.append((path, path.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
    return corpus


def classify(mod: str, self_path: pathlib.Path, corpus, root: pathlib.Path, rel_targets=None, short_counts=None) -> str:
    """Return ``"prod"``, ``"tests"`` or ``"none"`` for ``mod``'s reachability."""
    short = mod.rsplit(".", 1)[-1]
    if short == "__main__":
        # ``python -m pkg`` entry point: invoked by name, not imported.
        # Every package has one, so the short-name heuristic below would
        # also "reference" all of them from any single ``__main__`` import.
        return "prod"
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
    # The short-name heuristic (``from src.common import counter_value``)
    # is only sound when the short name is unique among src/ modules.
    # Generic names (``models``, ``__init__``-style leaves) collide across
    # packages: ``from .models import X`` in an unrelated package used to
    # mask truly unreferenced ``src.tasks.models`` /
    # ``src.integrations.models`` (orphan cluster27).  Non-unique short
    # names must be referenced by dotted path or relative import instead.
    unique_short = short_counts is None or short_counts.get(short, 0) <= 1
    short_re = (
        re.compile(rf"(?:from|import)\s+[\w\.]*\b{re.escape(short)}\b")
        if unique_short else None
    )
    quoted_re = re.compile(rf"[\"']{re.escape(mod)}[\"']")
    rel_targets = rel_targets or {}
    tests_dir = root / "tests"
    seen_tests_only = False
    for path, text in corpus:
        if path == self_path:
            continue
        hit = (
            dotted_re.search(text)
            or path_re.search(text)
            or (short_re is not None and short_re.search(text))
            or quoted_re.search(text)
            or mod in rel_targets.get(path, ())
        )
        if not hit:
            continue
        try:
            is_test = path.relative_to(root).parts[0] == tests_dir.name
        except ValueError:
            is_test = False
        if not is_test:
            return "prod"
        seen_tests_only = True
    return "tests" if seen_tests_only else "none"


#: 包内相对导入：``from . import x`` / ``from .. import x`` / ``from .mod import x``，
#: 以及带括号的多行写法。原先只按 "import <名字>" 匹配文本，import 后面若是
#: ``paths, rescue`` 这种逗号列表，第二个名字就抓不到 —— ``src.selfupgrade.rescue``
#: 因此被误判成零引用。
_REL_IMPORT_RE = re.compile(
    r"^[ \t]*from[ \t]+(\.+)[ \t]*([\w\.]*)[ \t]+import[ \t]+(\([^)]*\)|[^\n]+)",
    re.MULTILINE,
)


def relative_import_targets(path: pathlib.Path, text: str, root: pathlib.Path) -> set[str]:
    """把相对导入展开成绝对点分名，供 :func:`classify` 精确比对。

    只做名字展开，不检查符号是否真的存在 —— 扫描器本来就是文本启发式，这里
    补的是"按文件自身所在包还原 `.`/`..` 的层级"这一层，避免再漏掉包内导入。
    """
    try:
        parts = list(path.relative_to(root).with_suffix("").parts)
    except ValueError:
        return set()
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    package = parts if path.name == "__init__.py" else parts[:-1]

    targets: set[str] = set()
    for match in _REL_IMPORT_RE.finditer(text):
        dots, suffix, names = match.group(1), match.group(2), match.group(3)
        up = len(dots) - 1
        base = package[: len(package) - up] if up else list(package)
        head = ".".join([*base, suffix] if suffix else list(base))
        if suffix:
            targets.add(head)
        for raw in names.strip().strip("()").split(","):
            name = raw.split(" as ")[0].strip().strip("()").strip()
            if not name or name == "*":
                continue
            targets.add(f"{head}.{name}" if head else name)
    return targets


def find_orphans(root: pathlib.Path):
    """Return ``(orphans, test_only)`` -- both as sorted lists of module names."""
    corpus = read_corpus(root)
    rel_targets = {path: relative_import_targets(path, text, root) for path, text in corpus}
    modules = list(iter_modules(root))
    short_counts: dict[str, int] = {}
    for name, _ in modules:
        short = name.rsplit(".", 1)[-1]
        short_counts[short] = short_counts.get(short, 0) + 1
    orphans, test_only = [], []
    for name, path in modules:
        verdict = classify(name, path, corpus, root, rel_targets, short_counts)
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
    data = yaml.safe_load(registry_path.read_text(encoding="utf-8")) or {}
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
        if classification not in CLASSIFICATIONS:
            raise SystemExit(
                f"ERROR: {module} classification {classification!r} is not "
                f"one of {sorted(CLASSIFICATIONS)} (the vocabulary the "
                "registry header documents)."
            )
        reason = (item.get("reason") or "").strip()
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
