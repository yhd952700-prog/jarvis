import csv, hashlib, json, sqlite3
from src.documents.sqlite_job import export_sqlite_csv


def _make_db(path):
    con = sqlite3.connect(path)
    con.execute('CREATE TABLE "名单 2026" (姓名 TEXT, 城市 TEXT, 备注 BLOB, 空值 TEXT)')
    con.execute('INSERT INTO "名单 2026" VALUES (?,?,?,?)',
                ("叶宏达", "Tijuana", b"\x00\x01", None))
    con.execute('INSERT INTO "名单 2026" VALUES (?,?,?,?)',
                ("贾维斯", "含,逗号", None, "x"))
    con.execute('CREATE TABLE empty_table (id INTEGER)')
    con.execute('CREATE VIEW v_names AS SELECT 姓名 FROM "名单 2026"')
    con.commit(); con.close()


def test_sqlite_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    _make_db(src / "盲抽库.db")
    (src / "坏库.sqlite").write_bytes(b"not a database at all")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = export_sqlite_csv(src, out)
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.reader((out / "盲抽库__名单 2026.csv").open(
        encoding="utf-8", newline="")))
    assert rows == [["姓名", "城市", "备注", "空值"],
                    ["叶宏达", "Tijuana", "base64:AAE=", ""],
                    ["贾维斯", "含,逗号", "", "x"]]
    assert list(csv.reader((out / "盲抽库__empty_table.csv").open(
        encoding="utf-8", newline=""))) == [["id"]]
    assert not list(out.glob("*v_names*"))
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "盲抽库.db"][0]
    assert entry["tables"] == 2 and entry["rows"] == 2
    table = [t for t in entry["table_files"]
             if t["table"] == "名单 2026"][0]
    assert table["output_sha256"] == hashlib.sha256(
        (out / table["output"]).read_bytes()).hexdigest()


def test_sqlite_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_sqlite_csv(src, src / "out"); assert False
    except ValueError:
        pass
