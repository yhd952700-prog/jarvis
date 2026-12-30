import csv, hashlib
from src.documents.fdx_job import export_fdx_csv

FDX = """<?xml version="1.0" encoding="UTF-8"?>
<FinalDraft DocumentType="Script" Template="No" Version="5">
<Content>
<Paragraph Type="Scene Heading"><Text>INT. SECRETPLACE XYZ - DAY</Text></Paragraph>
<Paragraph Type="Action"><Text>SecretActionXYZ walks in.</Text></Paragraph>
<Paragraph Type="Character"><Text>SECRETCHARACTERXYZ</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>SecretDialogueXYZ here.</Text></Paragraph>
<Paragraph Type="Parenthetical"><Text>(whispering SecretParenXYZ)</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>More SecretDialogueTwoXYZ.</Text></Paragraph>
<Paragraph Type="Transition"><Text>CUT TO:</Text></Paragraph>
<Paragraph Type="Scene Heading"><Text>EXT. SECRETSTREET XYZ - NIGHT</Text></Paragraph>
<Paragraph Type="Shot"><Text>SecretShotXYZ</Text></Paragraph>
</Content>
<TitlePage><Content>
<Paragraph Type="Title"><Text>SecretTitleXYZ</Text></Paragraph>
<Paragraph><Text>SecretAuthorXYZ</Text></Paragraph>
</Content></TitlePage>
</FinalDraft>
"""
PLAIN = """<?xml version="1.0"?><FinalDraft><Content>
<Paragraph Type="Scene Heading"><Text>INT. SOMEWHERE - DAY</Text></Paragraph>
</Content></FinalDraft>"""
DOCTYPE = """<?xml version="1.0"?><!DOCTYPE FinalDraft [<!ENTITY x "y">]>
<FinalDraft><Content><Paragraph Type="Action"><Text>&x;</Text></Paragraph>
</Content></FinalDraft>"""

def test_fdx_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.fdx").write_text(FDX, encoding="utf-8")
    (src / "b.fdx").write_text(PLAIN, encoding="utf-8")
    (src / "bad.fdx").write_text("<html></html>", encoding="utf-8")
    (src / "xxe.fdx").write_text(DOCTYPE, encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "fdx.csv"
    m = export_fdx_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 2 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.fdx"]
    assert a["scene_heading_count"] == "2"
    assert a["action_count"] == "1"
    assert a["character_count"] == "1"
    assert a["dialogue_count"] == "2"
    assert a["parenthetical_count"] == "1"
    assert a["transition_count"] == "1"
    assert a["shot_count"] == "1"
    assert a["titlepage_count"] == "2"
    assert a["paragraph_count"] == "9"
    assert rows["b.fdx"]["scene_heading_count"] == "1"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretAuthorXYZ", "SECRETPLACE",
              "SecretActionXYZ", "SECRETCHARACTERXYZ", "SecretDialogueXYZ",
              "SecretParenXYZ", "SecretDialogueTwoXYZ", "SECRETSTREET",
              "SecretShotXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_fdx_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_fdx_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
