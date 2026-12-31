"""cluster42: shipped ui2-workbench tree outside budget/scan.

The whole ui2-workbench tree is copied into the bundle
(build_cloud_bundle _copy_tree), but measure_budget only
sized sw.js + rig/** and only external-scanned assets/,
rig/, manifest and index: a root extra.html, an
icons/icon-1024.png or a new media/ subdir shipped
unmeasured and unscanned. Shipped .htm/.yaml/.toml/.ini/.sh
text and extensionless files were likewise sized as non-JS
payload but never external-scanned.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXT = "https://cdn.example/x.js"


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _root(tmp_path, extra=None):
    m = _module()
    r = tmp_path
    (r / "ui2-clean/assets").mkdir(parents=True)
    (r / "ui2-clean/icons").mkdir()
    (r / "ui2-workbench/rig").mkdir(parents=True)
    (r / "frontend/src/workbench").mkdir(parents=True)
    files = {
        "ui2-clean/index.html":
            f"<html>{m.ISLANDS_START}bundle{m.ISLANDS_END}</html>",
        "ui2-clean/assets/a.js": "x=1",
        "ui2-clean/manifest.webmanifest": "{}",
        "ui2-workbench/manifest.webmanifest": "{}",
        "ui2-workbench/index.html": "<html>twin</html>",
        "ui2-workbench/sw.js": "x=1",
        "ui2-workbench/rig/r.js": "x=1",
        "frontend/src/workbench/entry.ts": "export {}\n",
    }
    files.update(extra or {})
    for rel, content in files.items():
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png",
                 "icon-512-maskable.png"):
        (r / "ui2-clean/icons" / name).write_bytes(b"PNG")
    return m, r


def test_workbench_extras_sized_and_scanned(tmp_path):
    m, r = _root(tmp_path, {
        "ui2-workbench/extra.html": f'<script src="{EXT}"></script>',
        "ui2-workbench/media/poster.png": b"x" * 5000,
        "ui2-workbench/icons/icon-1024.png": b"x" * 4000,
        "ui2-workbench/build.py": "x=1\n",
    })
    measured = m.measure_budget(r)
    assert measured["external_script_or_style_refs_max"] == 1
    assert measured["workbench_other_asset_max_raw_bytes"] == 5000
    assert measured["workbench_other_assets_total_max_raw_bytes"] == \
        5000 + 4000 + len(f'<script src="{EXT}"></script>') + 4
    assert measured["_workbench_other_file_count"] == 4


def test_text_suffixes_and_extensionless_scanned(tmp_path):
    m, r = _root(tmp_path, {
        "ui2-clean/assets/page.htm": f'<script src="{EXT}"></script>',
        "ui2-clean/assets/conf.yaml": f'importScripts("{EXT}")',
        "ui2-clean/assets/_redirects": f'<script src="{EXT}"></script>',
        "ui2-workbench/tool.sh": f'importScripts("{EXT}")',
    })
    measured = m.measure_budget(r)
    assert measured["external_script_or_style_refs_max"] == 4


def test_budget_keys_registered():
    import json
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    assert budget["workbench_other_asset_max_raw_bytes"] == 149800
    assert budget["workbench_other_assets_total_max_raw_bytes"] == 275000
