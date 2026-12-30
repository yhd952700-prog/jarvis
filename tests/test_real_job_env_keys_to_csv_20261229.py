import csv, hashlib, json
from src.documents.env_job import export_env_keys_csv

def test_env_keys_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / ".env").write_text(
        "# comment\nexport API_KEY=super-secret-value\nEMPTY=\n"
        "API_KEY=second-secret\nQUOTED=\"quoted secret\"\n",
        encoding="utf-8")
    (src / "app.env").write_text("DATABASE_URL=postgres://u:p@host/db\n",
                                 encoding="utf-8")
    (src / ".env.local").write_text("LOCAL_FLAG=1\n", encoding="utf-8")
    (src / "bad.env").write_bytes(b"BROKEN=\xff\xfe\x00binary")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "环境键清单.csv"
    m = export_env_keys_csv(src, out)
    assert m["converted"] == 3 and m["keys"] == 5
    assert m["failed"] == 1 and m["skipped"] == 1
    text = out.read_text(encoding="utf-8")
    for secret in ("super-secret-value", "second-secret",
                   "quoted secret", "postgres://", "u:p@host"):
        assert secret not in text
    manifest_text = (out.parent / "manifest.json").read_text(
        encoding="utf-8")
    for secret in ("super-secret-value", "second-secret",
                   "quoted secret", "postgres://"):
        assert secret not in manifest_text
    rows = list(csv.DictReader(text.splitlines()))
    by_source = {}
    for row in rows:
        by_source.setdefault(row["source"], []).append(
            (row["key"], row["has_value"]))
    assert by_source[".env"] == [("API_KEY", "yes"), ("EMPTY", "no"),
                                 ("QUOTED", "yes")]
    assert by_source["app.env"] == [("DATABASE_URL", "yes")]
    assert by_source[".env.local"] == [("LOCAL_FLAG", "yes")]
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads(manifest_text)["keys"] == 5

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_env_keys_csv(src, out); assert False
        except ValueError:
            pass
