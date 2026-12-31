import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _norm(s):
    return re.sub(r"[-_.]+", "-", s.lower())


def _req_names():
    names = []
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-")):
            continue
        m = re.match(r"([A-Za-z0-9_.\-]+)", line)
        if m:
            names.append(m.group(1))
    return names


def test_notice_covers_every_requirements_package():
    notice = _norm((ROOT / "NOTICE.md").read_text(errors="replace"))
    missing = [n for n in _req_names() if _norm(n) not in notice]
    assert missing == [], f"NOTICE.md missing {len(missing)}: {missing[:10]}"


def test_notice_header_points_at_full_inventory():
    head = (ROOT / "NOTICE.md").read_text(errors="replace")[:2000]
    assert "LICENSE-INVENTORY" in head
    inv = json.loads((ROOT / "compliance/LICENSE-INVENTORY.json").read_text())
    assert inv["count"] == len(_req_names())
