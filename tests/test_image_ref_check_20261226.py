"""Image-ref check 2026-12-26: markdown image refs must resolve on disk.

Inline ![alt](src), reference-style ![alt][label] and <img src> in
markdown; external/data URLs registered, not probed; code fences/spans
are examples. PWA manifest icons and the service-worker /ui2 icon
mapping must also point at real files.
"""
import json
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__"}
IMG = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)")
REF = re.compile(r"!\[[^\]]*\]\[([^\]]*)\]")
DEF = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*<?([^)\s>]+)>?", re.M)
TAG = re.compile(r"<img\s+[^>]*src=[\"']([^\"']+)[\"']", re.I)


def _md_files():
    out = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        out += [os.path.join(dp, f) for f in fn
                if f.lower().endswith((".md", ".markdown"))]
    return sorted(out)


def test_markdown_image_refs_resolve():
    bad = []
    for path in _md_files():
        text = open(path, encoding="utf-8", errors="replace").read()
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"~~~.*?~~~", "", text, flags=re.S)
        text = re.sub(r"``.*?``", "", text, flags=re.S)
        text = re.sub(r"`[^`]*`", "", text)
        defs = {k.lower(): v for k, v in DEF.findall(text)}
        srcs = [m.group(1) for m in IMG.finditer(text)]
        srcs += [m.group(1) for m in TAG.finditer(text)]
        for label in REF.findall(text):
            if label.lower() in defs:
                srcs.append(defs[label.lower()])
            else:
                bad.append((os.path.relpath(path, ROOT), f"[{label}]"))
        for src in srcs:
            if re.match(r"^(https?:)?//", src) or src.startswith(
                    ("data:", "blob:", "#")):
                continue
            part = urllib.parse.unquote(src.split("#")[0].split("?")[0])
            if not part:
                continue
            dest = (os.path.join(ROOT, part.lstrip("/"))
                    if part.startswith("/") else os.path.normpath(
                        os.path.join(os.path.dirname(path), part)))
            if not os.path.isfile(dest):
                bad.append((os.path.relpath(path, ROOT), src))
    assert bad == []


def test_manifest_and_sw_icons_exist():
    for rel in ("ui2-clean/manifest.webmanifest",
                "ui2-workbench/manifest.webmanifest"):
        path = os.path.join(ROOT, rel)
        icons = json.load(open(path, encoding="utf-8"))["icons"]
        assert icons
        for icon in icons:
            dest = os.path.normpath(os.path.join(
                os.path.dirname(path), icon["src"]))
            assert os.path.isfile(dest), (rel, icon["src"])
    for name in ("icon-192.png", "icon-512.png"):
        assert os.path.isfile(os.path.join(
            ROOT, "ui2-workbench", "icons", name))
