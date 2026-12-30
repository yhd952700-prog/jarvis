"""Every catalog job runs a REAL sample through its entry endpoint.

wiring115 repayment item 3: empty-source runs + named lib skips reported
as "accounted" do not prove Hughes can use a job. Each of the 98 jobs
gets a real sample file (real PNG/XLSX/PDF/ZIP/... bytes, not empty
folders) posted to its frontend_entry endpoint and must return 200 with
a positive primary count, zero failures, and a non-empty output. Jobs
whose declared library is absent must answer honest 503 naming the
library (never bare 500, never fake success); full-deps CI runs all 98.
Panel landed b357; real backend cutover + public CI still owed, so this
does not close repayment item 3 by itself.
"""
import importlib.util
import io
import json
import plistlib
import sqlite3
import tarfile
import wave
import zipfile

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import catalog, router

_LIB_GATED = {
    "pdf-merge": "pypdf", "pdf-split": "pypdf", "pdf-extract": "pypdf",
    "feeds-to-csv": "feedparser", "subtitles-to-csv": "pysubs2",
}
_PRIMARY = ("converted", "generated", "merged", "split", "extracted",
            "archived", "placed", "pages", "duplicate_groups")


def png(src, name="a.png"):
    from PIL import Image
    Image.new("RGB", (64, 48), (200, 30, 30)).save(src / name)

def xlsx(src, name="a.xlsx"):
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.append(["name", "qty"]); ws.append(["jar", 5])
    wb.save(src / name)

SAMPLES = {}
def s(job, fn): SAMPLES[job] = fn
def text(name, content):
    return lambda src: (src / name).write_text(content, encoding="utf-8")
def binary(name, data):
    return lambda src: (src / name).write_bytes(data)

s("docs-convert", text("a.md", "# Title\n\nhello world\n"))
s("docs-html", text("a.md", "# Title\n\nhello **world**\n"))
for j in ("images-webp", "images-resize", "images-contact-sheet", "images-to-pdf", "images-strip-metadata"):
    s(j, lambda src: png(src))
def pdf(src):
    try:
        from pypdf import PdfWriter
    except ImportError:
        # minimal pdf bytes fallback
        (src / "a.pdf").write_bytes(b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"); return
    w = PdfWriter(); w.add_blank_page(200, 200)
    with open(src / "a.pdf", "wb") as fh: w.write(fh)
for j in ("pdf-merge", "pdf-split", "pdf-extract"): s(j, pdf)
s("sheets-merge", lambda src: xlsx(src))
s("sheets-to-csv", lambda src: xlsx(src))
s("archive-zip", text("a.txt", "hello zip\n"))
def dup(src):
    (src / "a.txt").write_text("same\n"); (src / "b.txt").write_text("same\n")
s("files-duplicates", dup)
VCF = "BEGIN:VCARD\nVERSION:3.0\nFN:Alice Example\nEMAIL:alice@example.com\nEND:VCARD\n"
s("contacts-to-csv", text("a.vcf", VCF)); s("contacts-merge", text("a.vcf", VCF))
ICS = "BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//x//y//EN\nBEGIN:VEVENT\nUID:1@example.com\nDTSTAMP:20261230T000000Z\nDTSTART:20261231T100000Z\nDTEND:20261231T110000Z\nSUMMARY:Meeting\nEND:VEVENT\nEND:VCALENDAR\n"
s("calendar-to-csv", text("a.ics", ICS)); s("calendar-merge", text("a.ics", ICS))
s("mail-to-csv", text("a.eml", "From: a@example.com\nTo: b@example.com\nSubject: Hi\nDate: Wed, 30 Dec 2026 00:00:00 +0000\n\nbody\n"))
s("plist-to-json", lambda src: (src / "a.plist").write_bytes(plistlib.dumps({"name": "x", "n": 1})))
s("json-to-csv", text("a.json", json.dumps([{"name": "jar", "qty": 5}])))
s("yaml-to-json", text("a.yaml", "name: jar\nqty: 5\n"))
s("toml-to-json", text("a.toml", 'name = "jar"\nqty = 5\n'))
s("text-merge", text("a.md", "# Note\n\nhello\n"))
s("xml-to-json", text("a.xml", "<root><name>jar</name><qty>5</qty></root>"))
s("ini-to-json", text("a.ini", "[app]\nname = jar\nqty = 5\n"))
s("csv-to-json", text("a.csv", "name,qty\njar,5\n"))
def sqlite(src):
    con = sqlite3.connect(src / "a.db"); con.execute("create table t(name text, qty int)")
    con.execute("insert into t values('jar',5)"); con.commit(); con.close()
s("sqlite-to-csv", sqlite)
s("bookmarks-to-csv", text("a.html", '<DL><DT><A HREF="https://example.com/" ADD_DATE="1700000000">Example</A></DL>'))
s("feeds-to-csv", text("a.rss", '<?xml version="1.0"?><rss version="2.0"><channel><title>t</title><link>https://example.com/</link><item><title>a</title><link>https://example.com/a</link></item></channel></rss>'))
s("subtitles-to-csv", text("a.srt", "1\n00:00:01,000 --> 00:00:02,000\nhello\n"))
s("gpx-to-csv", text("a.gpx", '<?xml version="1.0"?><gpx version="1.1" creator="x" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>t</name><trkseg><trkpt lat="1.0" lon="2.0"><ele>3</ele></trkpt></trkseg></trk></gpx>'))
s("geojson-to-csv", text("a.geojson", json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [1, 2]}, "properties": {"name": "x"}}]})))
s("har-to-csv", text("a.har", json.dumps({"log": {"version": "1.2", "entries": [{"startedDateTime": "2026-12-30T00:00:00Z", "request": {"method": "GET", "url": "https://example.com/"}, "response": {"status": 200}}]}})))
s("opml-to-csv", text("a.opml", '<?xml version="1.0"?><opml version="2.0"><head><title>t</title></head><body><outline text="a" xmlUrl="https://example.com/feed"/></body></opml>'))
s("mbox-to-csv", text("a.mbox", "From a@example.com Wed Dec 30 00:00:00 2026\nFrom: a@example.com\nSubject: Hi\n\nbody\n"))
s("tsv-to-csv", text("a.tsv", "name\tqty\njar\t5\n"))
def epub(src):
    with zipfile.ZipFile(src / "a.epub", "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/content.opf", '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Book</dc:title><dc:creator>Author</dc:creator><dc:language>en</dc:language></metadata><manifest><item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/></manifest></package>')
        z.writestr("OEBPS/c1.xhtml", "<html><body>hi</body></html>")
s("epub-to-csv", epub)
def wav(src):
    with wave.open(str(src / "a.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\x00\x00" * 800)
s("wav-to-csv", wav)
def tar(src):
    with tarfile.open(src / "a.tar", "w") as t:
        data = b"hello"; info = tarfile.TarInfo("a.txt"); info.size = len(data)
        t.addfile(info, io.BytesIO(data))
s("tar-to-csv", tar)
def zipf(src):
    with zipfile.ZipFile(src / "a.zip", "w") as z: z.writestr("a.txt", "hello")
s("zip-to-csv", zipf)
# cert: self-signed via cryptography if present else placeholder pem
def cert(src):
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        import datetime
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "example.com")])
        c = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
             .public_key(key.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc))
             .not_valid_after(datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc))
             .sign(key, hashes.SHA256()))
        (src / "a.pem").write_bytes(c.public_bytes(serialization.Encoding.PEM))
    except Exception:
        (src / "a.pem").write_text("-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n")
s("cert-to-csv", cert)
s("shortcut-to-csv", text("a.url", "[InternetShortcut]\nURL=https://example.com/\n"))
s("env-to-csv", text("a.env", "APP_NAME=jar\nSECRET_KEY=do-not-export\n"))
s("desktop-to-csv", text("a.desktop", "[Desktop Entry]\nType=Application\nName=Jar\nExec=/usr/bin/jar\n"))
s("reg-to-csv", text("a.reg", "Windows Registry Editor Version 5.00\n\n[HKEY_CURRENT_USER\\Software\\Jar]\n\"Name\"=\"jar\"\n"))
s("service-to-csv", text("a.service", "[Unit]\nDescription=Jar\n[Service]\nExecStart=/usr/bin/jar\n[Install]\nWantedBy=multi-user.target\n"))
s("cron-to-csv", text("a.cron", "0 9 * * * /usr/bin/jar run\n"))
# cron file naming may need crontab name; probe will tell
s("hosts-to-csv", text("hosts", "127.0.0.1 localhost\n192.168.1.1 router\n"))
s("patch-to-csv", text("a.patch", "diff --git a/x.txt b/x.txt\n--- a/x.txt\n+++ b/x.txt\n@@ -1 +1 @@\n-old\n+new\n"))
s("log-to-csv", text("a.log", "2026-12-30T00:00:00Z INFO started\n2026-12-30T00:01:00Z ERROR failed\n"))
def torrent(src):
    # bencode minimal
    info = b"d4:name3:jar12:piece lengthi16384e6:pieces20:" + b"\x00"*20 + b"6:lengthi5ee"
    (src / "a.torrent").write_bytes(b"d8:announce19:https://example.com4:info" + info + b"e")
s("torrent-to-csv", torrent)
s("cue-to-csv", text("a.cue", 'FILE "a.wav" WAVE\n  TRACK 01 AUDIO\n    TITLE "Song"\n    INDEX 01 00:00:00\n'))
s("m3u-to-csv", text("a.m3u", "#EXTM3U\n#EXTINF:123,Artist - Song\nsong.mp3\n"))
s("kml-to-csv", text("a.kml", '<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>p</name><Point><coordinates>1,2,0</coordinates></Point></Placemark></Document></kml>'))
s("svg-to-csv", text("a.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>'))
s("tcx-to-csv", text("a.tcx", '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities><Activity Sport="Running"><Id>2026-01-01T00:00:00Z</Id><Lap><Track><Trackpoint><Time>2026-01-01T00:00:01Z</Time></Trackpoint></Track></Lap></Activity></Activities></TrainingCenterDatabase>'))
s("musicxml-to-csv", text("a.musicxml", '<?xml version="1.0"?><score-partwise version="3.1"><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1"><measure number="1"><note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration></note></measure></part></score-partwise>'))
s("xspf-to-csv", text("a.xspf", '<?xml version="1.0"?><playlist version="1" xmlns="http://xspf.org/ns/0/"><trackList><track><title>Song</title><location>song.mp3</location></track></trackList></playlist>'))
s("xmp-to-csv", text("a.xmp", '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title><rdf:Alt><rdf:li xml:lang="x-default">Photo</rdf:li></rdf:Alt></dc:title></rdf:Description></rdf:RDF></x:xmpmeta>'))
s("fb2-to-csv", text("a.fb2", '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><description><title-info><book-title>Book</book-title><author><first-name>A</first-name><last-name>B</last-name></author></title-info></description><body><section><p>hi</p></section></body></FictionBook>'))
s("osm-to-csv", text("a.osm", '<?xml version="1.0"?><osm version="0.6"><node id="1" lat="1.0" lon="2.0"><tag k="name" v="x"/></node></osm>'))
s("tmx-to-csv", text("a.tmx", '<?xml version="1.0"?><map version="1.10" orientation="orthogonal" width="2" height="2" tilewidth="32" tileheight="32"><tileset firstgid="1" name="t" tilewidth="32" tileheight="32"><image source="t.png" width="64" height="64"/></tileset><layer id="1" name="l" width="2" height="2"><data encoding="csv">1,0,0,1</data></layer></map>'))
s("dae-to-csv", text("a.dae", '<?xml version="1.0"?><COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><library_geometries><geometry id="g"><mesh><source id="s"><float_array id="fa" count="3">0 0 0</float_array></source></mesh></geometry></library_geometries></COLLADA>'))
s("gltf-to-csv", text("a.gltf", json.dumps({"asset": {"version": "2.0"}, "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}], "accessors": [{"componentType": 5126, "count": 1, "type": "VEC3"}]})))
s("obj-to-csv", text("a.obj", "o Cube\nv 0 0 0\nv 1 0 0\nv 1 1 0\nf 1 2 3\n"))
s("stl-to-csv", text("a.stl", "solid cube\n facet normal 0 0 1\n  outer loop\n   vertex 0 0 0\n   vertex 1 0 0\n   vertex 1 1 0\n  endloop\n endfacet\nendsolid cube\n"))
s("ply-to-csv", text("a.ply", "ply\nformat ascii 1.0\nelement vertex 1\nproperty float x\nproperty float y\nproperty float z\nend_header\n0 0 0\n"))
s("dxf-to-csv", text("a.dxf", "0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nLayer1\n10\n0.0\n20\n0.0\n11\n1.0\n21\n1.0\n0\nENDSEC\n0\nEOF\n"))
s("step-to-csv", text("a.step", "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nFILE_NAME('a','2026-12-30',(''),(''),'','','');\nFILE_SCHEMA(('AP214'));\nENDSEC;\nDATA;\n#1=CARTESIAN_POINT('',(0.,0.,0.));\nENDSEC;\nEND-ISO-10303-21;\n"))
def iges(src):
    def line(content, section, seq):
        return content.ljust(72)[:72] + section + str(seq).rjust(7)
    rows = [line("Start", "S", 1),
            line("1H,,1H;,4Hfile,", "G", 1),
            line("     110       1       0       0       0       0       0       0", "D", 1),
            line("     110       0       0       1       0       0       0       0", "D", 2),
            line("110,0.,0.,0.,1.,1.,1.;               1", "P", 1),
            line("S      1G      1D      2P      1", "T", 1)]
    (src / "a.iges").write_text("\n".join(rows) + "\n", encoding="utf-8")
s("iges-to-csv", iges)
s("off-to-csv", text("a.off", "OFF\n1 0 0\n0 0 0\n"))
s("x3d-to-csv", text("a.x3d", '<?xml version="1.0"?><X3D version="3.3"><Scene><Shape><Box size="1 1 1"/></Shape></Scene></X3D>'))
s("wrl-to-csv", text("a.wrl", "#VRML V2.0 utf8\nShape { geometry Box { size 1 1 1 } }\n"))
s("bib-to-csv", text("a.bib", "@article{key1, author={Alice}, title={Paper}, journal={J}, year={2026}}\n"))
s("ris-to-csv", text("a.ris", "TY  - JOUR\nAU  - Alice\nTI  - Paper\nPY  - 2026\nER  - \n"))
s("enw-to-csv", text("a.enw", "%0 Journal Article\n%A Alice\n%T Paper\n%D 2026\n"))
s("nbib-to-csv", text("a.nbib", "PMID- 12345\nTI  - Paper\nAU  - Alice\nDP  - 2026\n"))
s("ciw-to-csv", text("a.ciw", "%0 Journal Article\n%T Paper\n%A Alice\n%J Journal\n"))
s("ged-to-csv", text("a.ged", "0 HEAD\n1 GEDC\n2 VERS 5.5.1\n0 @I1@ INDI\n1 NAME Alice /Example/\n0 TRLR\n"))
s("lrc-to-csv", text("a.lrc", "[ti:Song]\n[ar:Artist]\n[00:01.00]hello\n"))
s("tex-to-csv", text("a.tex", "\\documentclass{article}\n\\title{Paper}\n\\begin{document}\n\\maketitle\nHello\n\\end{document}\n"))
s("adoc-to-csv", text("a.adoc", "= Title\n\nHello world.\n"))
s("rst-to-csv", text("a.rst", "Title\n=====\n\nHello world.\n"))
s("org-to-csv", text("a.org", "#+TITLE: Notes\n* Heading\nHello\n"))
s("textile-to-csv", text("a.textile", "h1. Title\n\nHello world.\n"))
s("pod-to-csv", text("a.pod", "=head1 NAME\n\nJar - tool\n\n=head1 SYNOPSIS\n\njar run\n\n=cut\n"))
s("creole-to-csv", text("a.creole", "= Title\n\nHello **world**\n"))
s("mediawiki-to-csv", text("a.mediawiki", "= Title =\n\nHello [[Link]]\n"))
s("gemtext-to-csv", text("a.gmi", "# Title\n\nHello\n=> https://example.com Link\n"))
s("typst-to-csv", text("a.typ", "= Title\n\nHello world.\n"))
s("fountain-to-csv", text("a.fountain", "Title: Script\n\nINT. ROOM - DAY\n\nALICE\nHello.\n"))
s("fdx-to-csv", text("a.fdx", '<?xml version="1.0"?><FinalDraft DocumentType="Script" Template="No" Version="1"><Content><Paragraph Type="Scene Heading"><Text>INT. ROOM - DAY</Text></Paragraph></Content></FinalDraft>'))
s("ipynb-to-csv", text("a.ipynb", json.dumps({"cells": [{"cell_type": "code", "source": ["print(1)"], "outputs": [], "metadata": {}}], "metadata": {"kernelspec": {"name": "python3"}}, "nbformat": 4, "nbformat_minor": 5})))
s("drawio-to-csv", text("a.drawio", '<mxfile><diagram name="Page-1"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/><mxCell id="2" value="Box" vertex="1" parent="1"/></root></mxGraphModel></diagram></mxfile>'))
s("freemind-to-csv", text("a.mm", '<map version="1.0.1"><node TEXT="Root"><node TEXT="Child"/></node></map>'))



def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_every_job_runs_real_sample_via_entry(tmp_path):
    body = catalog()
    assert body["total"] == len(body["jobs"]) >= 98
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]
    ran, lib_absent = [], []
    for job in body["jobs"]:
        jid, entry = job["id"], job["frontend_entry"]
        case = tmp_path / jid
        case.mkdir()
        if jid == "qr-batch":
            src = case / "list.csv"
            src.write_text("name,content\nsite,https://example.com\n",
                           encoding="utf-8")
        elif jid == "archive-unzip":
            src = case / "a.zip"
            with zipfile.ZipFile(src, "w") as z:
                z.writestr("a.txt", "hello")
        else:
            src = case / "src"
            src.mkdir()
            assert jid in SAMPLES, f"no real sample for {jid}"
            SAMPLES[jid](src)
        out = (case / ("out" + entry["out_suffix"])
               if entry["out_kind"] == "file" else case / "out")
        r = _client().post(entry["endpoint"],
                           json={"src": str(src), "out": str(out),
                                 "options": {}})
        lib = _LIB_GATED.get(jid)
        if lib and importlib.util.find_spec(lib) is None:
            assert r.status_code == 503, (jid, r.text)
            assert lib in r.json()["detail"], (jid, r.text)
            lib_absent.append(jid)
            continue
        assert r.status_code == 200, (jid, r.text)
        manifest = r.json()["manifest"]
        assert manifest.get("failed", 0) == 0, (jid, manifest)
        assert any(manifest.get(k, 0) >= 1 for k in _PRIMARY), (jid, manifest)
        if entry["out_kind"] == "file":
            assert out.is_file() and out.stat().st_size > 0, jid
            if entry["out_suffix"] == ".csv":
                lines = out.read_text(encoding="utf-8").strip().splitlines()
                assert len(lines) >= 2, (jid, lines)  # header + real row
        else:
            files = [p for p in out.rglob("*")
                     if p.is_file() and p.stat().st_size > 0]
            assert files, jid
        ran.append(jid)
    assert len(ran) + len(lib_absent) == body["total"]
    assert set(lib_absent) <= set(_LIB_GATED)
    if not lib_absent:
        assert len(ran) == body["total"]
