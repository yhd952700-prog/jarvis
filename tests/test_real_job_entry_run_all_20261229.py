"""Every catalog job runs through its frontend_entry contract endpoint.

Panel simulation: src/out paths are built ONLY from contract fields
(src_kind/out_kind/src_suffix/out_suffix), exactly what the line2
generic panel can know. Empty source folder per job; honest empty
refusals (no image to merge into PDF, no sheet to merge) must be a
400 with a human reason, never a fake success. Jobs whose declared
library is absent in this environment are skipped by name; in CI
with full deps every job must run.

Repayment honesty: endpoint-runnable != Hughes can click. Frontend
panel landed (b357); real backend cutover still owed.
"""
import importlib.util
import zipfile

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.real_jobs_api import router

# job -> declared library that must be installed for it to run
_LIB_GATED = {
    "pdf-merge": "pypdf",
    "pdf-split": "pypdf",
    "pdf-extract": "pypdf",
    "feeds-to-csv": "feedparser",
    "subtitles-to-csv": "pysubs2",
}
# empty source honestly refused with 400 (never fake empty deliverable).
# pdf trio joined in wiring114: with pypdf installed (lock version) their
# empty source is an honest 400 too -- wiring113 skipped them by name and
# never saw it. When pypdf is absent they are lib-skipped before running.
_EMPTY_REFUSED = {"images-to-pdf", "sheets-merge",
                  "pdf-merge", "pdf-split", "pdf-extract"}


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_every_job_runs_via_entry_contract(tmp_path):
    body = _client().get("/v1/real-jobs/catalog").json()
    assert body["total"] == len(body["jobs"]) >= 98
    assert body["api_pending"] == 0
    assert body["frontend_connected"] == body["total"]  # b357 panel landed
    ran, refused, skipped = [], [], []
    for job in body["jobs"]:
        entry = job["frontend_entry"]
        lib = _LIB_GATED.get(job["id"])
        if lib and importlib.util.find_spec(lib) is None:
            skipped.append(job["id"])
            continue
        case = tmp_path / job["id"]
        case.mkdir()
        if entry["src_kind"] == "file":
            src = case / ("src" + (entry["src_suffix"] or ".txt"))
            if entry["src_suffix"] == ".zip":
                with zipfile.ZipFile(src, "w") as z:
                    z.writestr("a.txt", "hi")
            else:
                src.write_text("hello\n", encoding="utf-8")
        else:
            src = case / "src"
            src.mkdir()
        if entry["out_kind"] == "file":
            assert entry["out_suffix"], job["id"]
            out = case / ("out" + entry["out_suffix"])
        else:
            assert entry["out_suffix"] is None, job["id"]
            out = case / "out"
        r = _client().post(entry["endpoint"],
                           json={"src": str(src), "out": str(out),
                                 "options": {}})
        if job["id"] in _EMPTY_REFUSED:
            assert r.status_code == 400, (job["id"], r.text)
            assert "没有可" in r.json()["detail"]
            refused.append(job["id"])
            continue
        assert r.status_code == 200, (job["id"], r.text)
        assert r.json()["ok"] is True
        assert r.json()["job_id"] == job["id"]
        ran.append(job["id"])
    # every job accounted: ran + honest refusal + named lib skip = total
    assert len(ran) + len(refused) + len(skipped) == body["total"]
    assert set(refused) == _EMPTY_REFUSED - set(skipped)
    assert set(skipped) <= set(_LIB_GATED)
    if not skipped:
        assert len(ran) == body["total"] - len(_EMPTY_REFUSED)


def test_entry_suffix_contract_values():
    body = _client().get("/v1/real-jobs/catalog").json()
    by_id = {j["id"]: j["frontend_entry"] for j in body["jobs"]}
    assert by_id["freemind-to-csv"]["out_suffix"] == ".csv"
    assert by_id["sheets-merge"]["out_suffix"] == ".xlsx"
    assert by_id["contacts-merge"]["out_suffix"] == ".vcf"
    assert by_id["calendar-merge"]["out_suffix"] == ".ics"
    assert by_id["text-merge"]["out_suffix"] == ".md"
    assert by_id["archive-zip"]["out_suffix"] == ".zip"
    assert by_id["files-duplicates"]["out_suffix"] == ".json"
    assert by_id["images-contact-sheet"]["out_suffix"] == ".png"
    assert by_id["images-to-pdf"]["out_suffix"] == ".pdf"
    assert by_id["pdf-merge"]["out_suffix"] == ".pdf"
    assert by_id["archive-unzip"]["src_suffix"] == ".zip"
    assert by_id["archive-unzip"]["out_suffix"] is None
    assert by_id["docs-convert"]["out_suffix"] is None
    for entry in by_id.values():
        if entry["out_suffix"]:
            assert entry["out_suffix"] in entry["out_placeholder"]


def test_lib_gated_jobs_run_real_samples(tmp_path):
    """The 5 wiring113 lib-skipped jobs with real sample files.

    Empty-source runs alone do not prove these work; each gets a real
    PDF/RSS/SRT sample through its entry endpoint and must convert >=1.
    Skipped by name only when the declared library is truly absent.
    """
    import pytest

    samples = {}

    def pdf_sample(src):
        pypdf = pytest.importorskip("pypdf")
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with open(src / "a.pdf", "wb") as fh:
            writer.write(fh)

    samples["pdf-merge"] = (pdf_sample, "out.pdf", "merged")
    samples["pdf-split"] = (pdf_sample, "out", "split")
    samples["pdf-extract"] = (pdf_sample, "out.csv", "extracted")
    samples["feeds-to-csv"] = (
        lambda src: (src / "a.rss").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<rss version="2.0"><channel><title>t</title>'
            "<link>https://example.com/</link>"
            "<item><title>a</title><link>https://example.com/a</link>"
            "</item></channel></rss>", encoding="utf-8"),
        "out.csv", "converted")
    samples["subtitles-to-csv"] = (
        lambda src: (src / "a.srt").write_text(
            "1\n00:00:01,000 --> 00:00:02,000\nhello\n",
            encoding="utf-8"),
        "out.csv", "converted")
    for job_id, (setup, out_name, count_key) in samples.items():
        lib = _LIB_GATED[job_id]
        if importlib.util.find_spec(lib) is None:
            continue  # named skip, accounted in the run-all test
        case = tmp_path / job_id
        src = case / "src"
        src.mkdir(parents=True)
        setup(src)
        r = _client().post("/v1/real-jobs/run/" + job_id,
                           json={"src": str(src),
                                 "out": str(case / out_name),
                                 "options": {}})
        assert r.status_code == 200, (job_id, r.text)
        manifest = r.json()["manifest"]
        assert manifest[count_key] >= 1, (job_id, manifest)
