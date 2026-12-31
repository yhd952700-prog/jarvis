"""notice-check 20261226: template/docs frontend notices + payload license union."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _read(p):
    f = ROOT / p
    if f.is_file():
        return f.read_text(encoding="utf-8")
    # sparse checkout may hide tracked files; read committed blob
    import subprocess
    return subprocess.check_output(
        ["git", "show", f"HEAD:{p}"], cwd=ROOT, text=True)

def test_template_frontend_section_matches_docs():
    tpl = _read("packaging/third-party-notices.template.txt")
    docs = _read("docs/compliance/THIRD-PARTY-NOTICES.txt")
    # summary line identical
    tline = [l for l in tpl.splitlines() if l.startswith("- 前端 bundle")][0]
    dline = [l for l in docs.splitlines() if l.startswith("- 前端 bundle")][0]
    assert tline == dline
    # a34: table grew 32 -> 51 rows (frontend batches) without the
    # guard following; derive the count from the summary line and
    # pin section-4 rows 1..N in both copies instead of hardcoding.
    n = int(re.search(r"前端 bundle 依赖：(\d+) 个", tline).group(1))
    assert n >= 51, n
    for text in (tpl, docs):
        sec = text.split("## 4.", 1)[1].split("## 5.", 1)[0]
        rows = [int(r) for r in re.findall(r"^\| (\d+) \|", sec, re.M)]
        assert rows == list(range(1, n + 1)), rows[-3:]
    for name in ("monaco-editor", "@xterm/xterm", "pdfjs-dist", "highlight.js",
                 "@fullcalendar/react", "worker-f"):
        assert name in tpl, name

def test_template_license_refs_exist_in_payload_sources():
    tpl = _read("packaging/third-party-notices.template.txt")
    refs = set(re.findall(r"(?<![\w/])licenses/([A-Za-z0-9._-]+\.(?:txt|terms))", tpl))
    have = {p.name for p in (ROOT / "packaging/licenses").iterdir()}
    have |= {p.name for p in (ROOT / "docs/compliance/licenses").iterdir()}
    missing = sorted(r for r in refs if r not in have and "dist-info" not in r)
    assert missing == [], missing

def test_stage_copies_frontend_licenses_and_required():
    stage = _read("packaging/stage_payload.py")
    assert "docs\" / \"compliance\" / \"licenses\"" in stage or 'docs/compliance/licenses' in stage
    gen = _read("packaging/third_party_notices.py")
    for name in ("Workbox-MIT.txt", "Monaco-MIT.txt", "Pdfjs-Apache-2.0.txt",
                 "HighlightJs-BSD-3-Clause.txt"):
        assert name in gen, name
    doc = _read("docs/NOTICE-CHECK-20261226.md")
    assert "32" in doc and "Workbox-MIT" in doc
