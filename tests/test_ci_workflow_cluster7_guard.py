"""Evidence uploads must not silently vanish (cluster7).

Cluster6 made every upload declare missing-file behaviour, but two
evidence surfaces still declared the silent option: the lint job's
full Bandit collection ran with `|| true` and uploaded with
if-no-files-found: ignore, so a Bandit crash (bad flag, broken pin)
stayed green with no artifact at all; release-readiness uploaded its
independent verification record with warn, so the record could be
missing while the job passed. Bandit rc=1 means findings (collection
is non-blocking by design, the HIGH gate lives in the security job);
rc>1 means the scanner itself failed and must go red.
"""
import pathlib

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"


def _blocks(path):
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        if "actions/upload-artifact@" not in line:
            continue
        indent = len(line) - len(line.lstrip())
        block = [line]
        for nxt in lines[i + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) < indent:
                break
            block.append(nxt)
        yield "\n".join(block)


def test_evidence_uploads_error_when_missing():
    want = {"bandit-results-lint": "ci.yml",
            "independent-verification-record": "release-readiness.yml"}
    for name, fname in want.items():
        blocks = [b for b in _blocks(WF / fname) if f"name: {name}" in b]
        assert len(blocks) == 1, (name, len(blocks))
        assert "if-no-files-found: error" in blocks[0], name


def test_bandit_collection_distinguishes_findings_from_crash():
    text = (WF / "ci.yml").read_text()
    assert 'bandit -r src/ -f json -o bandit-results.json || true' not in text
    assert 'if [ "$rc" -gt 1 ]' in text
