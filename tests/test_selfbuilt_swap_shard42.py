"""shard42: toast_spec judgement spec deleted, frontend is sole authority.

src/common/toast_spec.py (109 lines) had zero production callers in
src/scripts/sidecar/packaging/installer; the live toast stack/dedupe/TTL
implementation is in ui2-clean/index.html (guarded by
test_product_specs_ui_guards). A second backend spec copy is judgement
layer, not a function -- deleted with its dedicated tests.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD_DIRS = ("src", "scripts", "sidecar", "packaging", "installer")


def test_toast_spec_module_deleted():
    assert not (ROOT / "src/common/toast_spec.py").exists()


def test_no_production_reference_to_toast_spec():
    offenders = []
    for name in PROD_DIRS:
        base = ROOT / name
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if {"vendor", "node_modules", "__pycache__"} & set(path.parts):
                continue
            if path.is_file() and path.suffix in (".py", ".ts", ".tsx", ".js", ".html"):
                if "toast_spec" in path.read_text(encoding="utf-8", errors="ignore"):
                    offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
