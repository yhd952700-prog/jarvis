"""Windows installer artifact completeness must be verified per file.

upload-artifact's if-no-files-found: error only fires when NO path
matches at all. With seven paths listed, six can silently vanish and
the upload still reports green -- exactly how the 2026-12-18 formal
package artifact shipped without upgrade.zip and the lgpl MANIFEST
while SHA256SUMS.txt listed both. The verify step checked the exe
and payload internals but never the other artifact paths. Pin: every
path in the jarvis-windows-installer upload list must be named in
the verify step, which must throw on a missing one.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "windows-installer.yml"


def _upload_paths(text):
    m = re.search(
        r"name: jarvis-windows-installer\n(?:.*\n)*?\s+path: \|\n"
        r"((?:\s+dist/\S+\n)+)",
        text,
    )
    assert m, "windows-installer has no jarvis-windows-installer upload list"
    return [line.strip() for line in m.group(1).splitlines() if line.strip()]


def _verify_block(text):
    m = re.search(r"- name: Verify installer artifact exists\n", text)
    assert m, "windows-installer has no verify step"
    rest = text[m.end():]
    nxt = re.search(r"\n      - name: ", rest)
    return rest[:nxt.start()] if nxt else rest


def test_every_artifact_path_is_verified_before_upload():
    text = WF.read_text()
    paths = _upload_paths(text)
    assert len(paths) >= 7, f"artifact path list shrank: {paths}"
    verify = _verify_block(text)
    for path in paths:
        win = path.replace("/", "\\")
        assert '"' + win + '"' in verify, (
            f"{path} is uploaded but never verified; upload-artifact "
            "only errors when zero paths match, so this file can "
            "silently drop out of the installer artifact"
        )
    assert "Missing installer artifact file" in verify


def test_upload_still_errors_when_nothing_matches():
    text = WF.read_text()
    block = text.split("name: jarvis-windows-installer", 1)[1]
    assert "if-no-files-found: error" in block.split("retention-days")[0]
