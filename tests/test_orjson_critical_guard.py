"""orjson Critical (CVE-2026-120506) must never re-enter any lock.

tools-verify run 53302275160 (SBOM batch34): the home-assistant
exact-pinned closure carried orjson==3.13.0, grype
``--fail-on critical`` exited 2 and every later POC step was
skipped -- the scan caught it, but only after dispatch, wasting
the whole run. orjson has no fixed release (3.10.6-3.13.0
affected, PYSEC-2026-4406 / GHSA-x24x-6cph-g679, heap OOB write
in compact serializer); the direct dependency was removed
2026-12-31 and JSON goes through pydantic-core
(src/common/json_codec). Faces whose closure carries orjson
(langflow, home-assistant, stanza>=1.15) stay BLOCKED, not
installed, until upstream ships a fixed release.

This guard moves the catch to pre-push: no packaging lock,
requirements.txt or uv.lock may pin orjson, the grype critical
gate must stay armed, and .trivyignore must stay entry-free.
meteorjson 3.13.0 is the Trail of Bits patched fork (transitive
via langgraph-sdk/langsmith/opik, src zero import) and is not
the vulnerable package; it must not be confused with orjson.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCKS = sorted((ROOT / "packaging").glob("*.txt")) + [
    ROOT / "requirements.txt"]
PIN = re.compile(r"^orjson\s*(==|>=|<=|~=|!=|<|>)", re.M)


def test_no_lock_pins_orjson():
    assert len(LOCKS) >= 10, "lock census floor: deletion must not go green"
    offenders = [p.name for p in LOCKS
                 if PIN.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert offenders == [], (
        f"orjson pinned in {offenders}: CVE-2026-120506 Critical has "
        "no fixed release; block the face, never lower the scan gate")


def test_uv_lock_has_no_orjson_package():
    text = (ROOT / "uv.lock").read_text(encoding="utf-8", errors="ignore")
    assert 'name = "orjson"' not in text
    assert 'name = "meteorjson"' in text  # patched fork stays distinct


def test_grype_critical_gate_stays_armed():
    yml = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "grype sbom:/tmp/sbom.json --fail-on critical" in yml
    assert not (ROOT / ".grype.yaml").exists()
    assert not (ROOT / ".grype.yml").exists()


def test_trivyignore_stays_entry_free():
    lines = [ln.strip() for ln in (ROOT / ".trivyignore").read_text(
        encoding="utf-8").splitlines()]
    entries = [ln for ln in lines if ln and not ln.startswith("#")]
    assert entries == [], f".trivyignore entries {entries}: fix, never ignore"
