"""Frontend source-reachability guard (backlog cluster7).

Every file under frontend/src must be reachable from a vite entry
(import graph, relative + @/ alias) or registered below as a
non-bundle file with a reason. Dead source otherwise typechecks
forever, ships in the repo, and nobody notices it is never built.
Stale registrations (file gone, or now reachable) also fail, so the
registry cannot rot. Every vite config must be referenced by a
package.json script, and every --config in scripts must exist, so
no build config is silently never run.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
SRC = FRONTEND / "src"

NON_BUNDLE = {
    "src/generated/api-client.ts": "generated registry, read by guards",
    "src/lib/uiCopyGate.ts": "copy wordlist, read by login-copy guard",
    "src/vite-env.d.ts": "ambient vite types",
    "src/lazy/monaco-env.d.ts": "ambient monaco types",
}

IMPORT = re.compile(
    r"""(?:from\s+|import\s*\(\s*|import\s+)["']([^"']+)["']""")
ENTRY = re.compile(r'resolve\(__dirname,\s*"(src/[^"]+)"\)')
EXTS = ("", ".ts", ".tsx", ".js", ".json")


def _src_files():
    return {p.relative_to(FRONTEND).as_posix()
            for p in SRC.rglob("*") if p.is_file()}


def _entries():
    out = set()
    for cfg in FRONTEND.glob("vite.*.config.ts"):
        out.update(ENTRY.findall(cfg.read_text(encoding="utf-8")))
    return out


def _resolve(src, imp, files):
    imp = imp.split("?")[0]
    if imp.startswith("@/"):
        base = "src/" + imp[2:]
    elif imp.startswith("."):
        base = Path(src).parent.joinpath(imp).as_posix()
        # normalise ../ segments without touching the filesystem
        parts = []
        for seg in base.split("/"):
            if seg == "..":
                if parts:
                    parts.pop()
            elif seg != ".":
                parts.append(seg)
        base = "/".join(parts)
    else:
        return None
    if not base.startswith("src/"):
        return None  # node_modules asset (monaco codicon css)
    for ext in EXTS:
        if base + ext in files:
            return base + ext
    for ext in (".ts", ".tsx"):
        cand = base + "/index" + ext
        if cand in files:
            return cand
    return "MISSING:" + base


def _reachable(files):
    seen, stack, missing = set(), sorted(_entries()), []
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        if not cur.endswith((".ts", ".tsx", ".js")):
            continue
        text = (FRONTEND / cur).read_text(encoding="utf-8", errors="ignore")
        for imp in IMPORT.findall(text):
            hit = _resolve(cur, imp, files)
            if hit is None:
                continue
            if hit.startswith("MISSING:"):
                missing.append(f"{cur} -> {imp}")
            else:
                stack.append(hit)
    return seen, missing


def test_every_src_file_reachable_or_registered():
    files = _src_files()
    entries = _entries()
    assert entries, "no vite entries found (sparse checkout?)"
    for entry in sorted(entries):
        assert entry in files, f"vite entry missing: {entry}"
    reachable, missing = _reachable(files)
    assert not missing, f"unresolved relative imports: {missing}"
    orphans = sorted(files - reachable - set(NON_BUNDLE))
    assert not orphans, (
        "frontend/src files reachable from no vite entry and not "
        f"registered non-bundle: {orphans}")
    for rel, reason in NON_BUNDLE.items():
        assert reason.strip(), f"non-bundle registration lacks reason: {rel}"
        assert rel in files, f"stale non-bundle registration, gone: {rel}"
        assert rel not in reachable, (
            f"stale non-bundle registration, now reachable: {rel}")


def test_every_vite_config_has_a_script():
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    scripts = "\n".join(pkg["scripts"].values())
    configs = sorted(p.name for p in FRONTEND.glob("vite.*.config.ts"))
    assert configs, "no vite configs found (sparse checkout?)"
    for cfg in configs:
        assert cfg in scripts, f"vite config run by no script: {cfg}"
    for cfg in re.findall(r"--config\s+(\S+)", scripts):
        assert (FRONTEND / cfg).is_file(), f"script config missing: {cfg}"
