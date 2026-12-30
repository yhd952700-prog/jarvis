import csv, hashlib
from src.documents.fountain_job import export_fountain_csv

FOUNTAIN = """Title: SecretTitleXYZ
Author: SecretAuthorXYZ

# SecretSectionXYZ
= SecretSynopsisXYZ

INT. SECRETPLACE XYZ - DAY

SecretActionXYZ walks in. [[SecretNoteXYZ]]

SECRETCHARACTERXYZ
SecretDialogueXYZ here.
(whispering SecretParenXYZ)
More SecretDialogueTwoXYZ.

> SecretCenteredXYZ <

CUT TO:

EXT. SECRETSTREET XYZ - NIGHT

===
"""
PLAIN = "INT. SOMEWHERE - DAY\n\nAction.\n"

def test_fountain_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.fountain").write_text(FOUNTAIN, encoding="utf-8")
    (src / "b.fountain").write_text(PLAIN, encoding="utf-8")
    (src / "bad.fountain").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "fountain.csv"
    m = export_fountain_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.fountain"]
    assert a["scene_count"] == "2"
    assert a["character_count"] == "1"
    assert a["dialogue_count"] == "2"
    assert a["parenthetical_count"] == "1"
    assert a["transition_count"] == "1"
    assert a["section_count"] == "1"
    assert a["synopsis_count"] == "1"
    assert a["note_count"] == "1"
    assert a["centered_count"] == "1"
    assert a["page_break_count"] == "1"
    assert a["titlepage_count"] == "2"
    assert rows["b.fountain"]["scene_count"] == "1"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretAuthorXYZ", "SecretSectionXYZ",
              "SecretSynopsisXYZ", "SECRETPLACE", "SecretActionXYZ",
              "SecretNoteXYZ", "SECRETCHARACTERXYZ", "SecretDialogueXYZ",
              "SecretParenXYZ", "SecretDialogueTwoXYZ", "SecretCenteredXYZ",
              "SECRETSTREET"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_fountain_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_fountain_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
