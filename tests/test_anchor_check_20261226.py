"""Anchor check 2026-12-26: markdown #fragment links must resolve.

Same-file and cross-file markdown anchors follow GitHub heading slugs
(lowercase, punctuation dropped, spaces to hyphens, duplicates -1/-2).
#L<n> / #L<n>-L<m> line anchors must fall inside the target file.
External URLs are registered, not probed. Code fences/spans are examples.
"""
import collections
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)")
HREF = re.compile(r'href=["\']([^"\']+)["\']')
LINE_ANCHOR = re.compile(r"^L(\d+)(?:-L?(\d+))?$")


def _md_files():
    out = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        out += [os.path.join(dp, f) for f in fn if f.lower().endswith((".md", ".markdown"))]
    return sorted(out)


def _slug(heading):
    h = re.sub(r"<[^>]+>", "", heading.strip().lower())
    h = re.sub(r"[^\w\- ]", "", h, flags=re.UNICODE)
    return h.replace(" ", "-")


def _anchors(path, cache={}):
    if path in cache:
        return cache[path]
    seen, out, fence = collections.Counter(), set(), False
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.strip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if m:
            s = _slug(m.group(1))
            n = seen[s]
            seen[s] += 1
            out.add(s if n == 0 else f"{s}-{n}")
        out.update(re.findall(r'<a\s+[^>]*(?:name|id)=["\']([^"\']+)["\']', line))
        out.update(re.findall(r"\{#([A-Za-z0-9_\-]+)\}", line))
    cache[path] = out
    return out


def _line_count(path, cache={}):
    if path not in cache:
        cache[path] = sum(1 for _ in open(path, encoding="utf-8", errors="replace"))
    return cache[path]


def test_markdown_anchors_resolve():
    bad = []
    for path in _md_files():
        text = open(path, encoding="utf-8", errors="replace").read()
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"~~~.*?~~~", "", text, flags=re.S)
        text = re.sub(r"`[^`]*`", "", text)
        targets = [m.group(1) for m in LINK.finditer(text)]
        targets += [m.group(1) for m in HREF.finditer(text)]
        for target in targets:
            if "#" not in target:
                continue
            path_part, frag = target.split("#", 1)
            if not frag or re.match(r"^[a-z][a-z0-9+.-]*://", target):
                continue
            if path_part:
                pp = urllib.parse.unquote(path_part)
                dest = (os.path.join(ROOT, pp.lstrip("/")) if pp.startswith("/")
                        else os.path.normpath(os.path.join(os.path.dirname(path), pp)))
                if not os.path.isfile(dest):
                    continue  # missing file is doc-check's gate, not anchor's
            else:
                dest = path
            frag = urllib.parse.unquote(frag)
            line = LINE_ANCHOR.match(frag)
            if line:
                last = int(line.group(2) or line.group(1))
                if last > _line_count(dest):
                    bad.append((os.path.relpath(path, ROOT), target))
                continue
            if dest.lower().endswith((".md", ".markdown")) and frag not in _anchors(dest):
                bad.append((os.path.relpath(path, ROOT), target))
    baseline_path = os.path.join(ROOT, "scripts", "audit_anchor_baseline.txt")
    baseline = set()
    for line in open(baseline_path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line and not line.startswith("#"):
            rel, target = line.split("\t", 1)
            baseline.add((rel, target))
    bad_set = set(bad)
    # Ratchet (other a39): frozen vendored-skills stock only shrinks;
    # any new broken anchor fails, stale baseline entries fail.
    assert sorted(bad_set - baseline) == []
    assert sorted(baseline - bad_set) == []
