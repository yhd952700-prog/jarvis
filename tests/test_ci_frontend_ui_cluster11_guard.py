"""Hash-pinned frontend/host files must check out byte-identical.

cluster11: precache revisions (sw.js), copy/en-dict twins, the
ui2-clean/ui2-workbench index byte-twin and the perf-budget byte
counts are all verified against LF bytes, but .gitattributes pinned
eol=lf only for packaging/licenses, docs/compliance, requirements.txt
and SBOM inputs. A Windows checkout with core.autocrlf=true (Git for
Windows default) would CRLF-convert ui2-clean/index.html,
ui2-workbench/sw.js, manifest.webmanifest, copy.inline.js, en.json
and every built asset, breaking revision/twin/budget guards on a
tree nobody edited. The three frontend/host trees now pin text
eol=lf, with png/glb/ttf explicitly binary so forced text can never
corrupt them. Every file in the trees must classify: a new extension
fails here until it is declared text or binary.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("frontend", "ui2-clean", "ui2-workbench")
TEXT_EXTS = {
    "css", "html", "js", "json", "md", "mjs", "py", "ts", "tsx", "txt",
    "webmanifest",
}
BINARY_EXTS = {"glb", "ico", "jpg", "jpeg", "png", "ttf", "webp", "woff",
               "woff2"}


def _pattern_regex(pattern):
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def _attributes():
    rules = []
    for line in (ROOT / ".gitattributes").read_text(
            encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        rules.append((_pattern_regex(parts[0]), parts[1:]))
    return rules


def _resolve(rules, path):
    """Last matching pattern wins per attribute, like git."""
    resolved = {}
    for regex, attrs in rules:
        if not regex.match(path):
            continue
        for attr in attrs:
            if attr == "binary":
                resolved["binary"] = True
                resolved["text"] = False
            elif attr.startswith("-"):
                resolved[attr[1:]] = False
            elif "=" in attr:
                key, value = attr.split("=", 1)
                resolved[key] = value
            else:
                resolved[attr] = True
    return resolved


def _tree_files():
    for tree in TREES:
        base = ROOT / tree
        assert base.is_dir(), tree
        for path in sorted(base.rglob("*")):
            if path.is_file() and "node_modules" not in path.parts:
                yield path.relative_to(ROOT).as_posix()


def test_every_frontend_host_file_classifies_text_or_binary():
    unclassified = []
    for rel in _tree_files():
        name = rel.rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in TEXT_EXTS | BINARY_EXTS and name != "LICENSE":
            unclassified.append(rel)
    assert unclassified == []


def test_text_files_pin_eol_lf_and_binary_files_stay_binary():
    rules = _attributes()
    bad = []
    for rel in _tree_files():
        name = rel.rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        attrs = _resolve(rules, rel)
        if ext in BINARY_EXTS:
            if attrs.get("binary") is not True or attrs.get("text"):
                bad.append((rel, attrs))
        elif ext in TEXT_EXTS or name == "LICENSE":
            if attrs.get("text") is not True or attrs.get("eol") != "lf":
                bad.append((rel, attrs))
    assert bad == []
