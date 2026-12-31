"""ci-frontend-ui-cluster8: every vite config must be built in CI.

frontend-gates only ran build:islands. That chain covers 12 of the 15
vite.*.config.ts files; vite.sw, vite.monaco and vite.file-preview
build shipped artifacts (ui2-workbench/sw.js, monaco assets,
assets/file-preview.js) yet no workflow ever ran them, so a broken
service-worker/monaco/file-preview build stayed CI-green until someone
built locally. Every vite config must be reachable from a build script
the frontend-gates job actually runs.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _ci_built_configs():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    scripts = pkg.get("scripts", {})
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    job = ci.split("\n  frontend-gates:", 1)[1]
    job = re.split(r"\n  [a-z][a-z0-9-]*:\n", job, maxsplit=1)[0]
    built = set()
    for name in re.findall(r"npm run ([\w:.-]+)", job):
        for config in re.findall(r"vite\.[\w-]+\.config\.ts", scripts.get(name, "")):
            built.add(config)
    return built


def test_every_vite_config_is_built_by_frontend_gates():
    configs = {p.name for p in (ROOT / "frontend").glob("vite.*.config.ts")}
    assert configs, "no vite configs found"
    missing = sorted(configs - _ci_built_configs())
    assert not missing, (
        "vite configs never built in CI frontend-gates "
        f"(shipped artifacts unguarded): {missing}"
    )
