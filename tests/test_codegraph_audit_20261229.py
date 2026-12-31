from src.common.index_value import (
    code_graph_may_serve,
    judged_code_graph_index,
)

BASE = dict(space_bound=True, derivation="ast_deterministic",
            store="local_sqlite", freshness="fresh",
            tool_surface="explore_only", telemetry="off",
            install_route="pinned_package")


def test_fresh_local_ast_graph_serves():
    assert judged_code_graph_index(**BASE) == "serve_code_graph"
    assert code_graph_may_serve(**BASE) is True
    for surface in ("allowlisted_narrow",):
        kw = {**BASE, "tool_surface": surface}
        assert judged_code_graph_index(**kw) == "serve_code_graph"
    kw = {**BASE, "freshness": "syncing_labelled_stale"}
    assert judged_code_graph_index(**kw) == "serve_code_graph"


def test_llm_derived_or_remote_graph_never_serves_as_code_truth():
    kw = {**BASE, "derivation": "llm_summary"}
    assert judged_code_graph_index(**kw) == "refuse_llm_derived_graph"
    assert code_graph_may_serve(**kw) is False
    kw = {**BASE, "store": "remote_service"}
    assert judged_code_graph_index(**kw) == "refuse_remote_code_store"
    kw = {**BASE, "space_bound": False}
    assert judged_code_graph_index(**kw) == "refuse_space_unbound"


def test_stale_unlabelled_and_wide_surface_refuse():
    kw = {**BASE, "freshness": "stale_unlabelled"}
    assert judged_code_graph_index(**kw) == "refuse_stale_unlabelled"
    kw = {**BASE, "tool_surface": "all_tools_unlisted"}
    assert judged_code_graph_index(**kw) == "refuse_unlisted_tool_surface"
    kw = {**BASE, "telemetry": "on_unconsented"}
    assert judged_code_graph_index(**kw) == "refuse_telemetry_unconsented"
    kw = {**BASE, "install_route": "curl_pipe_shell"}
    assert judged_code_graph_index(**kw) == "refuse_unpinned_installer"


def test_garbage_never_serves():
    for key, bads in (
            ("space_bound", ("yes", 1, None)),
            ("derivation", ("AST", "", None, 1)),
            ("store", ("sqlite", "", None)),
            ("freshness", ("current", "", None)),
            ("tool_surface", ("explore", "*", None)),
            ("telemetry", ("disabled", "", None)),
            ("install_route", ("npm", "", None))):
        for bad in bads:
            kw = {**BASE, key: bad}
            assert judged_code_graph_index(**kw) is None
            assert code_graph_may_serve(**kw) is False
