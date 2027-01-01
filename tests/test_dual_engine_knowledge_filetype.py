"""Dual-engine 192A: knowledge filetype judgement TS sole authority.

The verdicts (suffix to MIME mapping and unknown
fallback, supported-suffix gate with error selection,
delegated/image/defensive extraction branch, supported
type list) live only in
sidecar/src/knowledge-filetype-judgement.ts;
src/ai/knowledge/text.py and service.py are thin
adapters probing the suffix locally. The filename
itself never crosses IPC, only the suffix. Core
unavailable fails closed.
"""
from __future__ import annotations

import pytest


def _text_module():
    """Load text.py bypassing heavy package inits and
    stubbing extractor/chunker/search-token data plane."""
    import importlib.util
    import sys
    import types
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if "src.ai.knowledge.text" in sys.modules and hasattr(
            sys.modules["src.ai.knowledge.text"], "_stubbed_for_test"):
        return sys.modules["src.ai.knowledge.text"]
    for name, rel in (("src", "src"), ("src.ai", "src/ai"),
                      ("src.ai.knowledge", "src/ai/knowledge"),
                      ("src.common", "src/common"),
                      ("src.knowledge", "src/knowledge")):
        if name not in sys.modules:
            pkg = types.ModuleType(name)
            pkg.__path__ = [str(root / rel)]
            sys.modules[name] = pkg
    # Stub isolation (CI shard23): stubs must not leak into later
    # tests in the shard -- import_integrity/lxml/spreadsheet saw
    # the stub extractors (no XlsxReadUnavailable) and failed.
    # text.py binds imported names at exec time, so restoring
    # sys.modules afterwards is safe.
    _stubbed = ("src.common.search_tokens", "src.knowledge.chunker",
                "src.knowledge.extractors")
    _saved = {name: sys.modules.get(name) for name in _stubbed}
    tokens = types.ModuleType("src.common.search_tokens")
    tokens.query_terms = lambda query, max_terms=32: []
    tokens.segment_text = lambda text: text
    tokens.token_runs = lambda query: []
    sys.modules.setdefault("src.common.search_tokens", tokens)
    chunker = types.ModuleType("src.knowledge.chunker")
    chunker.chunk_document_structured = lambda *a, **k: []
    sys.modules.setdefault("src.knowledge.chunker", chunker)
    extractors = types.ModuleType("src.knowledge.extractors")

    class ExtractionError(Exception):
        pass

    def extract_document(path, filename, allow_low_quality=False):
        return types.SimpleNamespace(
            text="extracted", file_type="pdf", title="t",
            page_count=1, metadata={})

    extractors.ExtractionError = ExtractionError
    extractors.extract_document = extract_document
    extractors.SUPPORTED_SUFFIXES = frozenset()
    sys.modules["src.knowledge.extractors"] = extractors
    spec = importlib.util.spec_from_file_location(
        "src.ai.knowledge.text", root / "src/ai/knowledge/text.py")
    module = importlib.util.module_from_spec(spec)
    module._stubbed_for_test = True
    sys.modules["src.ai.knowledge.text"] = module
    try:
        spec.loader.exec_module(module)
    finally:
        for name, original in _saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original
    return module


def test_contract_envelope_and_space_guard():
    from src.dual_engine import knowledge_filetype_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "knowledge_filetype_judgement", contract.GLOBAL_SPACE,
        {"phase": "supported"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.KnowledgeFiletypeContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_filetype_through_ts_core(tmp_path):
    text = _text_module()
    assert text.mime_for("a.PDF") == "application/pdf"
    assert text.mime_for("a.gif") == "image/gif"
    assert text.mime_for("a.exe") == "application/octet-stream"
    assert text.mime_for("noext") == "application/octet-stream"
    text.validate_suffix("a.docx")
    text.validate_suffix("a.gif")
    with pytest.raises(text.TextExtractionError) as caught:
        text.validate_suffix("a.exe")
    assert caught.value.code == "unsupported_file_type"
    assert caught.value.status == 415
    assert str(caught.value).startswith("不支持的文件类型：.exe；支持 ")
    with pytest.raises(text.TextExtractionError) as caught:
        text.validate_suffix("noext")
    assert "未知后缀" in str(caught.value)

    delegated = text.extract_content(tmp_path / "a.pdf", "a.pdf")
    assert delegated.text == "extracted"
    assert delegated.file_type == "pdf"
    image_path = tmp_path / "a.gif"
    image_path.write_bytes(b"GIF89a")
    image = text.extract_content(image_path, "a.gif", description="d")
    assert image.file_type == "gif"
    assert image.text_source == "image_metadata"
    assert image.metadata["ocr"] is False
    with pytest.raises(text.TextExtractionError):
        text.extract_content(tmp_path / "a.exe", "a.exe")

    types_list = text.supported_types()
    assert len(types_list) == 20
    assert types_list == sorted(types_list)
    assert "gif" in types_list
    assert "pdf" in types_list
