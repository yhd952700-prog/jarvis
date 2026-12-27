import math
import pytest
from src.knowledge.embedding import (
    EmbeddingPipeline, EmbeddingService, OllamaEmbedder,
    OpenAICompatibleEmbedder, _model_available,
)
from src.knowledge import local_embedding as le
from src.knowledge.embedding import EmbeddingUnavailableError

def test_pipeline_params_refuse_garbage():
    for kwargs in ({"chunk_size": "x"}, {"chunk_size": 0},
                   {"chunk_size": True}, {"chunk_overlap": -1},
                   {"chunk_size": 10, "chunk_overlap": 10},
                   {"separator": ""}, {"provider_key": ["x"]},
                   {"provider_key": "  "}):
        with pytest.raises(ValueError):
            EmbeddingPipeline(**kwargs)
    with pytest.raises(ValueError):
        EmbeddingService(provider_name=None)
    with pytest.raises(ValueError):
        EmbeddingPipeline(provider_key="mock").embed(123)

def test_embedder_construction_refuses_garbage():
    for kwargs in ({"model": ["m"], "base_url": "http://x", "api_key": "k"},
                   {"model": "m", "base_url": 123, "api_key": "k"},
                   {"model": "m", "base_url": "ftp://x", "api_key": "k"},
                   {"model": "m", "base_url": "http://x", "api_key": ""}):
        with pytest.raises(ValueError):
            OpenAICompatibleEmbedder(**kwargs)
    with pytest.raises(ValueError):
        OllamaEmbedder(model=None)
    with pytest.raises(ValueError):
        OllamaEmbedder(model="m", base_url=123)

def test_explicit_timeout_never_garbage():
    for bad in (float("nan"), float("inf"), -5, "x", True, []):
        emb = OpenAICompatibleEmbedder(
            model="m", base_url="http://x", api_key="k", timeout=bad)
        assert math.isfinite(emb.timeout) and 0.2 <= emb.timeout <= 600
    emb = OpenAICompatibleEmbedder(
        model="m", base_url="http://x/", api_key="k", timeout=5)
    assert emb.timeout == 5.0 and emb.base_url == "http://x"

def test_model_available_garbage_rows():
    assert _model_available([123, None, "nomic-embed-text:latest"],
                            "nomic-embed-text") is True
    assert _model_available(["a:latest"], 123) is False
    assert _model_available(None, "a") is False

def test_local_model_dir_and_pooling():
    assert le.local_model_present(123) is False
    with pytest.raises(ValueError):
        le.LocalOnnxEmbedder(model_dir=123)
    with pytest.raises(EmbeddingUnavailableError):
        le._cls_pool_normalize([[["a"]]], 1)
    with pytest.raises(EmbeddingUnavailableError):
        le._cls_pool_normalize([[[1.0, 2.0]]], 5)
    with pytest.raises(EmbeddingUnavailableError):
        le._cls_pool_normalize([[[float("nan"), 1.0]]], 1)
    rows = le._cls_pool_normalize([[[3.0, 4.0]]], 1)
    assert rows[0] == pytest.approx([0.6, 0.8])
