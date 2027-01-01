"""frontend-gates-fix10: shipped frontend notice versions match the lock.

THIRD-PARTY-NOTICES (and its packaging template) listed react/react-dom
19.2.8 and scheduler 0.27.0 -- versions from the deleted console tree --
while frontend/package-lock.json ships react 18.3.1 / scheduler 0.23.2.
oss-registry.yaml carried the same stale versions with console/
node_modules evidence paths. Every row of the frontend bundle table in
both notice files, and the react/react-dom/scheduler registry entries,
must equal the locked version in frontend/package-lock.json.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTICES = (
    "docs/compliance/THIRD-PARTY-NOTICES.txt",
    "packaging/third-party-notices.template.txt",
)
ROW_RE = re.compile(r"^\| \d+ \| ([^|]+?) \| ([^|]+?) \|", re.M)



def _frontend_rows(text):
    section = text.split("## 4. 前端 bundle 依赖", 1)[1].split("\n## ", 1)[0]
    return {name.strip(): ver.strip() for name, ver in ROW_RE.findall(section)}


def test_notice_frontend_versions_match_lock():
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    packages = lock["packages"]
    for rel in NOTICES:
        rows = _frontend_rows((ROOT / rel).read_text())
        assert len(rows) == 52, f"{rel}: {len(rows)} frontend rows, want 52"
        mismatched = {
            name: (ver, packages.get(f"node_modules/{name}", {}).get("version"))
            for name, ver in rows.items()
            if packages.get(f"node_modules/{name}", {}).get("version") != ver
        }
        assert mismatched == {}, f"{rel} notice vs lock: {mismatched}"


def test_oss_registry_react_versions_match_lock():
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    packages = lock["packages"]
    registry = (ROOT / "oss-registry.yaml").read_text()
    for name in ("react", "react-dom", "scheduler"):
        match = re.search(
            rf"^  - name: {re.escape(name)}\n    version: (\S+)",
            registry,
            re.M,
        )
        assert match, f"oss-registry.yaml: no {name} entry"
        locked = packages[f"node_modules/{name}"]["version"]
        assert match.group(1) == locked, (
            f"oss-registry {name}: {match.group(1)} != locked {locked}"
        )
