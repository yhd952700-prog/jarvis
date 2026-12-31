"""Frontend bundle notices must cover every direct dependency.

Section 4 of the third-party notices template is the shipped licence
register for the frontend bundle.  Direct dependencies added to
frontend/package.json without a same-batch row there ship unregistered
(19 were missing: radix/cmdk/three/dompurify/...), and the summary
count drifted with it.  Pin: every direct dep has a row with the locked
version and licence, the summary count equals the table row count, and
the generated docs copy carries the same table.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "packaging/third-party-notices.template.txt"
GENERATED = ROOT / "docs/compliance/THIRD-PARTY-NOTICES.txt"


def _section4_rows(text):
    section = text.split("## 4. 前端 bundle 依赖", 1)[1].split("\n## 5.", 1)[0]
    rows = {}
    for line in section.splitlines():
        m = re.match(r"\| \d+ \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|", line)
        if m:
            rows[m.group(1).strip()] = (m.group(2).strip(), m.group(3).strip())
    return rows


def _direct_deps():
    pkg = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))
    out = {}
    for name in pkg["dependencies"]:
        entry = lock["packages"]["node_modules/" + name]
        out[name] = (entry["version"], entry["license"])
    return out


def test_every_direct_frontend_dep_registered_in_notices():
    rows = _section4_rows(TEMPLATE.read_text(encoding="utf-8"))
    missing = []
    for name, (version, licence) in sorted(_direct_deps().items()):
        if name not in rows:
            missing.append(f"{name} {version} (no row)")
        elif rows[name][0] != version:
            missing.append(f"{name}: row {rows[name][0]} != locked {version}")
        elif licence.strip("()") not in rows[name][1]:
            missing.append(f"{name}: row licence {rows[name][1]!r} != locked {licence!r}")
    assert not missing, "unregistered frontend deps: " + "; ".join(missing)


def test_notices_summary_count_and_generated_copy_match_table():
    template = TEMPLATE.read_text(encoding="utf-8")
    rows = _section4_rows(template)
    m = re.search(r"前端 bundle 依赖：(\d+) 个", template)
    assert m, "summary frontend count missing"
    assert int(m.group(1)) == len(rows), (
        f"summary says {m.group(1)} frontend deps, section 4 table has {len(rows)} rows"
    )
    generated_rows = _section4_rows(GENERATED.read_text(encoding="utf-8"))
    assert generated_rows == rows, "docs/compliance copy section 4 drifted from template"
    assert "Workbox 虽声明为 devDependencies" not in template
    assert "console/ 内的图标" not in template  # deleted tree, fix11
    assert "console/ 内的图标" not in GENERATED.read_text(encoding="utf-8")


def test_notice_md_registers_radix_cmdk_gesture_and_no_stale_claims():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    for name in ("@radix-ui/react-popover", "cmdk", "@use-gesture/react"):
        assert name in notice, f"{name} used in frontend but absent from NOTICE.md"
    assert "cmdk was evaluated and rejected" not in notice
    assert "(npm, devDependencies)" not in notice
