"""Every artifact upload declares missing-file behaviour (cluster6).

upload-artifact defaults to if-no-files-found: warn, so a step whose
evidence file never got produced stays green and the artifact silently
does not exist. Seventeen uploads already declare the behaviour
explicitly (error/ignore/warn by intent); ci.yml's gate-contract junit
and multiuser's acceptance report did not, inheriting the silent
default. Both are the evidence for their job, so both now error.
"""
import pathlib

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"


def _upload_blocks(path):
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
        yield i + 1, "\n".join(block)


def test_every_artifact_upload_declares_missing_file_behaviour():
    bad = []
    for path in sorted(WF.glob("*.yml")):
        for lineno, block in _upload_blocks(path):
            if "if-no-files-found:" not in block:
                bad.append(f"{path.name}:{lineno}")
    assert not bad, bad
