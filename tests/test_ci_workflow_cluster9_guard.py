"""Evidence uploads must run even when the step before them fails.

A step without ``if: always()``/``failure()`` carries an implicit
``success()``: when the test/harness step goes red, GitHub skips the
upload, so the evidence artifact vanishes exactly when it is needed
and the ``if-no-files-found: error`` pinned by cluster6/7 never
fires. Every upload-artifact step must declare always()/failure(),
except product artifacts that only exist on success (allowlisted
with a reason; a stale allowlist entry is itself an offender).
"""
import pathlib

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"

# Product artifact: built only on success, uploading after a failed
# build would ship a partial installer. Success-only is correct here.
ALLOW = {("windows-installer.yml", "Upload installer artifact")}


def _uploads():
    found = []
    for path in sorted(WF.glob("*.yml")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            if "upload-artifact@" not in line or line.lstrip().startswith("#"):
                continue
            name = cond = None
            for prev in reversed(lines[:i]):
                stripped = prev.strip()
                if stripped.startswith("if:") and cond is None:
                    cond = stripped
                if stripped.startswith("- name:"):
                    name = stripped[len("- name:"):].strip()
                    break
            found.append((path.name, i + 1, name, cond or ""))
    return found


def test_evidence_uploads_run_on_failure():
    bad = [
        f"{f}:{n}: {name} if={cond or '(implicit success)'}"
        for f, n, name, cond in _uploads()
        if (f, name) not in ALLOW
        and "always()" not in cond
        and "failure()" not in cond
    ]
    assert bad == []


def test_allowlist_entries_still_exist():
    present = {(f, name) for f, _, name, _ in _uploads()}
    assert ALLOW <= present
