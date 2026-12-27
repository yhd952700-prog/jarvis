"""Guard: every backend /v1 family is either referenced by the workbench
main file or explicitly registered as not-yet-surfaced in the reconcile doc.
No silent invisibility (Hughes 2026-12-26)."""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "BACKEND-FRONTEND-RECONCILE-20261226.md"
INDEX = ROOT / "ui2-clean" / "index.html"
OPENAPI = ROOT / "openapi.yaml"


def _backend_families():
    fams = set()
    for line in OPENAPI.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^  (/[^:]+):\s*$", line)
        if m:
            parts = [x for x in m.group(1).split("/") if x]
            if len(parts) > 1 and parts[0] == "v1":
                fams.add(parts[1])
    return fams


def test_every_backend_family_surfaced_or_registered():
    doc = DOC.read_text(encoding="utf-8")
    index = INDEX.read_text(encoding="utf-8", errors="ignore")
    surfaced = set(re.findall(r"/v1/([a-z0-9_-]+)", index))
    missing = sorted(f for f in _backend_families() if f not in surfaced)
    for fam in missing:
        assert fam in doc and "没体现" in doc, (
            f"backend family {fam} neither surfaced in workbench nor "
            "registered as not-yet-surfaced in reconcile doc"
        )


def test_reconcile_doc_has_status_columns():
    doc = DOC.read_text(encoding="utf-8")
    for token in ("已接通", "只有入口", "没体现", "补法"):
        assert token in doc
