"""Frontend suggestion B slice A: PDF/xlsx/csv in-workbench preview.

Mature open source only (pdfjs-dist Apache-2.0, read-excel-file MIT,
papaparse MIT) as an independent lazy ES chunk; bytes only through
the existing JarvisAdapter.downloadFile channel
(GET /v1/files/download). The first-screen islands IIFE must stay
parser-free, and the old other/text fallback for these kinds is
replaced (csv leaves the text kind, pdf/xlsx leave other).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
FILES = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
    encoding="utf-8")
CHUNK = (ROOT / "frontend/src/workbench/file-preview-chunk.tsx").read_text(
    encoding="utf-8")


def test_kinds_replace_other_and_text_fallbacks():
    for kind in ('"pdf"', '"sheet"', '"csv"'):
        assert kind in FILES
    assert 'ext === "pdf"' in FILES
    assert 'ext === "xlsx"' in FILES
    assert 'ext === "csv"' in FILES
    # csv no longer falls into the plain-text kind.
    assert "json|csv|log" not in FILES
    assert "json|log" in FILES


def test_chunk_uses_mature_parsers_only():
    assert 'from "pdfjs-dist"' in CHUNK
    assert "Apache-2.0" in CHUNK
    assert 'from "read-excel-file/universal-single-thread"' in CHUNK
    assert 'from "papaparse"' in CHUNK
    assert "MIT" in CHUNK
    # The chunk parses host-fetched bytes only; it never calls /v1.
    assert 'fetch("/' not in CHUNK and "fetch(url)" in CHUNK
    assert "dangerouslySetInnerHTML" not in CHUNK
    assert "<style" not in CHUNK
    # Honest failure + labelled caps, nothing fabricated.
    assert "预览失败" in CHUNK
    assert "MAX_PDF_PAGES" in CHUNK and "MAX_ROWS" in CHUNK


def test_host_bytes_single_adapter_channel():
    # pdf/sheet/csv join image on the downloadFile byte channel;
    # text/other keep artifactText. No second fetch path.
    # ci-i: image joins the same byte channel; text kinds read via
    # readFileContent (artifactText channel retired in定版 host).
    assert 'a.kind==="image"||a.kind==="pdf"||a.kind==="sheet"||a.kind==="csv"' in HTML
    assert "A.downloadFile(a.path)" in HTML
    assert "A.readFileContent(a.path)" in HTML
    assert "artifactText" not in HTML
    assert "blobUrl" in HTML and "imageUrl" not in HTML.split(
        "onView:function")[1].split("onDownload")[0]


def test_lazy_chunk_not_in_first_screen():
    assert '"file-preview.js"' in FILES  # lazy-chunk bare name (ci-i)
    assert "lazyImport<FilePreviewModule>(" in FILES
    assert 'from "./lazy-chunk"' in FILES
    # Islands entry never imports the chunk or the parsers.
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    for term in ("file-preview-chunk", "pdfjs", "papaparse",
                 "read-excel-file"):
        assert term not in entry
    # Host island mentions the chunk in comments only; it imports
    # none of the parsers (they live solely in the lazy chunk).
    for term in ('from "pdfjs-dist"', 'from "papaparse"',
                 'from "read-excel-file'):
        assert term not in FILES
    cfg = (ROOT / "frontend/vite.file-preview.config.ts").read_text(
        encoding="utf-8")
    assert "ui2-clean/assets" in cfg and "file-preview.js" in cfg
    assert "emptyOutDir: false" in cfg
    pkg = json.loads((ROOT / "frontend/package.json").read_text(
        encoding="utf-8"))
    for dep in ("pdfjs-dist", "read-excel-file", "papaparse"):
        assert dep in pkg["dependencies"], dep
    assert "build:file-preview" in pkg["scripts"]


def test_licences_and_sbom_registered():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "pdfjs-dist 6.5.438" in notice
    assert "read-excel-file 9.3.30" in notice
    assert "papaparse 5.7.2" in notice
    sbom = json.loads((ROOT / "docs/compliance/sbom-cyclonedx.json")
                      .read_text(encoding="utf-8"))
    by_name = {c["name"]: c for c in sbom["components"]}
    assert by_name["pdfjs-dist"]["licenses"][0]["license"]["id"] == \
        "Apache-2.0"
    for name in ("read-excel-file", "papaparse", "fflate", "saxen",
                 "unzipper-esm", "worker-f"):
        assert by_name[name]["licenses"][0]["license"]["id"] == "MIT", name
    for txt in ("Pdfjs-Apache-2.0.txt", "ReadExcelFile-MIT.txt",
                "PapaParse-MIT.txt"):
        assert (ROOT / "docs/compliance/licenses" / txt).is_file(), txt
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    for name in ("pdfjs-dist", "read-excel-file", "papaparse"):
        assert f"name: {name}" in registry
