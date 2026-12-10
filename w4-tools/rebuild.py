#!/usr/bin/env python3
"""Wave 4 E5 frontend rebuild pipeline (from Wave 3 w3-tools/rebuild.py).
Usage: python3 rebuild.py <tag>
Steps: stage (console-src) -> sw.js precache refresh -> rsync promote
(excl. console-contract.json, --delete) -> resign -> guardrails 5/5 + OpenAPI.
All steps chained with && semantics: any failure exits nonzero.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
EVID = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild")
VENV_V6 = "/home/hatch/workspace/recovery/venv-v6/bin/python"

def run(cmd, cwd=None, log=None):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = r.stdout + r.stderr
    if log:
        Path(log).write_text(out)
        print(f"  -> log {log} ({len(out)} chars, rc={r.returncode})")
    else:
        print(out[-3000:])
    if r.returncode != 0:
        print(f"FAILED rc={r.returncode}: {' '.join(str(c) for c in cmd)}")
        sys.exit(r.returncode)
    return r

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "w4"
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    version = f"W4-{date}"
    run(["node", "scripts/stage.mjs"], cwd=ROOT / "console-src")
    nxt = ROOT / "console-next"
    assets = sorted(p.name for p in (nxt / "assets").iterdir() if p.is_file())
    print(f"built assets: {len(assets)}")
    sw = nxt / "sw.js"
    text = sw.read_text()
    precache = 'const PRECACHE_ASSETS = [' + ", ".join(f'"/assets/{a}"' for a in assets) + '];'
    assert re.search(r"const PRECACHE_ASSETS = \[[^\]]*\];", text), "PRECACHE_ASSETS pattern not found in sw.js"
    text2 = re.sub(r"const PRECACHE_ASSETS = \[[^\]]*\];", precache, text, count=1)
    assert re.search(r"const VERSION = '[^']*';", text2), "VERSION pattern not found in sw.js"
    text2 = re.sub(r"const VERSION = '[^']*';", f"const VERSION = '{version}';", text2, count=1)
    sw.write_text(text2)
    print(f"sw.js refreshed: VERSION={version}, {len(assets)} precache assets")
    run(["rsync", "-a", "--delete", "--exclude", "console-contract.json",
         str(nxt) + "/", str(ROOT / "console") + "/"])
    code = (
        "import json,sys; sys.path.insert(0, '.');"
        "from pathlib import Path;"
        "from src.upgrade.console_contract import build_stamp, console_files_under, read_backend_contract_from_source;"
        "mapping={str(p): p.read_bytes() for p in Path('console').rglob('*') if p.is_file()};"
        "files=console_files_under(mapping);"
        "contract=json.loads(Path('console/console-contract.json').read_text());"
        "stamp=build_stamp(files, backend_contract=read_backend_contract_from_source(Path('src/gateway/contract.py').read_text()), version=contract['frontend_version']);"
        "Path('console/console-contract.json').write_text(json.dumps(stamp, indent=2, ensure_ascii=False)+'\\n');"
        "print('files under console/:', len(files));"
        "print('fingerprint:', stamp['console_fingerprint']);"
        "print('files:', stamp['console_files'], 'api_contract:', stamp['api_contract'], 'version:', stamp['frontend_version'], 'built_at:', stamp['built_at'])"
    )
    r = subprocess.run([VENV_V6, "-c", code], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout + r.stderr)
    if r.returncode != 0:
        sys.exit(r.returncode)
    (EVID / f"w4-frontend-resign-{tag}.log").write_text(r.stdout + r.stderr)
    run([VENV_V6, "scripts/check_frontend_guardrails.py", "all", "--strict"], cwd=ROOT,
        log=str(EVID / f"w4-frontend-guardrails-{tag}.log"))
    run([VENV_V6, "scripts/verify_openapi_contract.py"], cwd=ROOT,
        log=str(EVID / f"w4-frontend-openapi-{tag}.log"))
    print("REBUILD PIPELINE OK:", tag)

if __name__ == "__main__":
    main()
