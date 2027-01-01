"""Document face guard: division-of-labour pins + choose-one honesty.

SBOM winner batch 4: the 714 ledger adjudicated docling + markitdown
as a division of labour (MarkItDown sole conversion authority,
docling-slim sole DoclingDocument validation/render), not a
delete-the-loser pair. This guard pins that verdict so no second
conversion authority creeps in and neither shipped entry loses its
backing package.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_markitdown_winner_pin_and_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"markitdown[pdf,docx,pptx]>=0.1.10"' in pyproject
    assert "sole authority" in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "markitdown==0.1.10" in req
    exit_src = (ROOT / "src/common/markdown_convert.py").read_text()
    assert "from markitdown import MarkItDown" in exit_src
    assert "enable_plugins=False" in exit_src
    # No other src module imports markitdown directly (single exit);
    # text_tools_api only probes presence via __import__.
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "markdown_convert.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from markitdown import" not in text, path
        assert "\nimport markitdown" not in text, path


def test_docling_winner_pin_and_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"docling-slim>=2.159.2"' in pyproject
    assert '"docling-core>=2.110.0"' in pyproject
    assert "no torch/OCR/model extras" in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "docling-slim==2.159.2" in req
    assert "docling-core==2.110.0" in req
    exit_src = (ROOT / "src/common/docling_doc.py").read_text()
    assert "from docling_core.types.doc import DoclingDocument" \
        in exit_src
    assert "MarkItDown stays" in exit_src
    assert "sole" in exit_src and "conversion authority" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "docling_doc.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from docling_core" not in text, path
        assert "from docling import" not in text, path
        assert "from docling." not in text, path
        assert "\nimport docling" not in text, path


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"doc-to-markdown"' in api
    assert '"docling-doc"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: markitdown" in registry
    assert "name: docling-slim" in registry
    assert "name: docling-core" in registry
    notice = (ROOT / "NOTICE.md").read_text()
    assert "markitdown (MIT, Microsoft)" in notice
    assert "docling-slim (MIT" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    assert "pkg:pypi/markitdown@0.1.10" in sbom
    assert "pkg:pypi/docling-slim@2.159.2" in sbom
    assert "pkg:pypi/docling-core@2.110.0" in sbom


def test_poc_and_workflow_pinned():
    poc = (ROOT / "scripts/document_poc.py").read_text()
    assert '"markitdown": "0.1.10"' in poc
    assert '"docling-slim": "2.159.2"' in poc
    assert '"docling-core": "2.110.0"' in poc
    assert "convert_to_markdown" in poc
    assert "docling_markdown" in poc
    assert "NOT_VERIFIED" in poc
    assert ":latest" not in poc
    wf = (ROOT / ".github/workflows/document-verify.yml").read_text()
    # cluster25: hashed pin file, not bare unhashed pip installs
    assert "--require-hashes" in wf
    assert "packaging/ci-document-poc-requirements.txt" in wf
    req = (ROOT / "packaging/ci-document-poc-requirements.txt").read_text()
    assert "markitdown==0.1.10" in req
    assert "docling-slim==2.159.2" in req
    assert "docling-core==2.110.0" in req
    assert "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf
