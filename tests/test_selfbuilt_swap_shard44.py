"""shard44: orphan breach-window Python client deleted.

src/dual_engine/breach_window.py (284 lines) was the Python calling
contract for the TS breach-window core; its only production consumer
was the compliance breach adapter, deleted with the compliance
package. Zero production references remained in
src/scripts/sidecar/packaging/installer -- only tests and a conftest
autouse fixture kept it alive. A client nobody calls is judgement
layer, not a function. The TS core and protocol entry stay; do not
re-add the Python client without a production caller.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD_DIRS = ("src", "scripts", "sidecar", "packaging", "installer")
NEEDLES = ("dual_engine.breach_window", "dual_engine/breach_window",
           "from src.dual_engine import breach_window")


def test_breach_window_client_deleted():
    assert not (ROOT / "src/dual_engine/breach_window.py").exists()


def test_no_production_reference_to_breach_window_client():
    offenders = []
    for name in PROD_DIRS:
        base = ROOT / name
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if {"vendor", "node_modules", "__pycache__"} & set(path.parts):
                continue
            if path.is_file() and path.suffix in (".py", ".ts", ".tsx",
                                                 ".js", ".html"):
                text = path.read_text(encoding="utf-8", errors="ignore")
                if any(needle in text for needle in NEEDLES):
                    offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
