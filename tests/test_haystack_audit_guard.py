from src.common.knowledge_value import (
    judged_rag_connection,
    rag_connection_may_wire,
)


def test_indexing_pipeline_wires_in_order():
    assert judged_rag_connection("converter", "splitter") == "connect"
    assert judged_rag_connection("splitter", "embedder") == "connect"
    assert judged_rag_connection("embedder", "writer") == "connect"


def test_query_pipeline_wires_in_order():
    assert judged_rag_connection("retriever", "ranker") == "connect"
    assert judged_rag_connection("ranker", "prompt_builder") == "connect"
    assert judged_rag_connection("prompt_builder", "generator") == "connect"
    assert rag_connection_may_wire("retriever", "prompt_builder") is True


def test_type_mismatch_refused_at_connect_time():
    # Generator fed raw documents / writer fed a prompt: Haystack
    # validates at connect(), Jarvis must refuse before running.
    assert judged_rag_connection("retriever", "generator") == \
        "refuse_type_mismatch"
    assert judged_rag_connection("prompt_builder", "writer") == \
        "refuse_type_mismatch"
    assert judged_rag_connection("generator", "retriever") == \
        "refuse_type_mismatch"
    assert rag_connection_may_wire("converter", "generator") is False


def test_garbage_never_wires():
    for bad in (None, "", "Retriever", "llm", 1, True, []):
        assert judged_rag_connection(bad, "generator") is None
        assert judged_rag_connection("retriever", bad) is None
        assert rag_connection_may_wire(bad, "generator") is False
