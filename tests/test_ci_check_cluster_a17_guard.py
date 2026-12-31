"""check a17: four-plus-param Any faces fail closed on evil
dict/list/str/int subclasses (membership/isinstance hooks must
never crash judgement; exact-type before vocab membership)."""
import pytest

from src.common.confluence_value import (
    confluence_optional_text_or_raise, confluence_text_or_raise)
from src.common.document_value import judged_document_conversion
from src.common.index_value import (
    judged_local_index_claim, local_index_may_claim)
from src.common.ingest_value import (
    judged_markdown_conversion, judged_parse_tier,
    judged_partition_strategy, markdown_conversion_may_run,
    parse_tier_may_run, partition_may_run)
from src.common.localmodel_value import (
    assess_verdict, judged_offline_session, session_may_claim_offline)
from src.common.microsoft_value import ms_text_or_raise
from src.common.note_value import judged_meeting_capture
from src.common.notion_value import ntn_text_or_raise
from src.common.remote_value import (
    judged_overlay_peer_access, overlay_peer_may_reach)
from src.common.secret_value import judged_secret_sync, secret_sync_may_run
from src.common.shell_cli_value import command_fields_or_none
from src.common.step_value import judged_step_visibility, step_may_show
from src.common.template_value import render_judged_template
from src.common.vector_value import timeout_or_default


class _Boom(Exception):
    pass


def _evil(base, val):
    class E(base):
        def __bool__(self):
            raise _Boom
        __eq__ = __hash__ = __repr__ = __str__ = __len__ = __iter__ = \
            __contains__ = __getitem__ = keys = get = items = values = \
            lambda self, *a: (_ for _ in ()).throw(_Boom)
    return E(val)


ES = lambda: _evil(str, "x")  # noqa: E731
ED = lambda: _evil(dict, {})  # noqa: E731
EL = lambda: _evil(list, [])  # noqa: E731
EI = lambda: _evil(int, 1)  # noqa: E731


def test_evil_four_plus_param_faces_fail_closed():
    # vocab membership positions, every other arg valid
    assert judged_parse_tier(ES(), "pdf", False, True) is None
    assert judged_parse_tier("flash", ES(), False, True) is None
    assert parse_tier_may_run(ES(), "pdf", False, True) is False
    assert judged_markdown_conversion(
        ES(), "local", False, False, False, False) is None
    assert judged_markdown_conversion(
        "pdf", ES(), False, False, False, False) is None
    assert markdown_conversion_may_run(
        ES(), "local", False, False, False, False) is False
    assert judged_partition_strategy(
        ES(), "pdf", True, False, True) is None
    assert judged_partition_strategy(
        "auto", ES(), True, False, True) is None
    assert partition_may_run(ES(), "pdf", True, False, True) is False
    assert judged_offline_session(ES(), True, False, True) is None
    assert session_may_claim_offline(ES(), True, False, True) is False
    assert judged_meeting_capture(
        ES(), True, "local", "local", "local") is None
    assert judged_meeting_capture(
        "device_audio", True, ES(), "local", "local") is None
    assert judged_secret_sync(
        ES(), "staging", True, True, 1, True) is None
    assert judged_secret_sync(
        "github", ES(), True, True, 1, True) is None
    assert judged_secret_sync(
        "github", "staging", True, True, EI(), True) is None
    assert secret_sync_may_run(
        ES(), "staging", True, True, 1, True) is False
    assert judged_step_visibility(ES(), "hidden", True, True) is None
    assert judged_step_visibility("tool", ES(), True, True) is None
    assert step_may_show(ES(), "hidden", True, True) is False
    idx = [True, True, True, "lexical_local", False, False, True,
           "public_source"]
    for pos in (3, 7):
        args = list(idx); args[pos] = ES()
        assert judged_local_index_claim(*args) is None
        assert local_index_may_claim(*args) is False
    doc = ["pdf", "local_file", True, False, "none", False, False,
           "json", False]
    for pos in (0, 1, 4, 7):
        args = list(doc); args[pos] = ES()
        assert judged_document_conversion(*args) is None
    pol = [{"source": "a", "destination": "b", "protocol": "tcp",
            "ports": [443], "enabled": True}]
    assert judged_overlay_peer_access(
        "a", "b", ES(), 443, pol, True) is None
    assert overlay_peer_may_reach("a", "b", ES(), 443, pol, True) is False
    bad = [dict(pol[0], protocol=ES())]
    assert judged_overlay_peer_access(
        "a", "b", "tcp", 443, bad, True) is None
    bad = [dict(pol[0], ports=ES())]
    assert judged_overlay_peer_access(
        "a", "b", "tcp", 443, bad, True) is None
    # isinstance text faces
    for fn in (lambda v: confluence_text_or_raise(v, "x"),
               lambda v: confluence_optional_text_or_raise(v, "x"),
               lambda v: ntn_text_or_raise(v, "x"),
               lambda v: ms_text_or_raise(v, "x")):
        with pytest.raises(ValueError):
            fn(ES())
    assert command_fields_or_none(
        ES(), "d", lambda: None, [], "cat") is None
    assert command_fields_or_none(
        "go", "d", lambda: None, ES(), "cat") is None
    assert command_fields_or_none(
        "go", "d", lambda: None, [ES()], "cat") is None
    assert render_judged_template(ES(), {}) is None
    assert render_judged_template("{name}", ED()) is None
    assert timeout_or_default(ES(), 5.0, 1.0, 9.0) == 5.0
    # nested evil values in assess rows
    row = {"backend": ES(), "tier": "available", "available": True,
           "model_source": "stub_echo", "detail_kind": "stub_detail"}
    out = assess_verdict({"backends": [row, ED()], "ready": True,
                          "status_tier": ES(), "pick": ES()})
    assert out["backends"] == [] and out["pick"] is None


def test_benign_four_plus_param_faces_preserved():
    assert judged_parse_tier("flash", "pdf", False, True) is not None
    assert judged_markdown_conversion(
        "pdf", "local", False, False, False, False) == "local"
    assert judged_partition_strategy(
        "auto", "pdf", True, False, True) is not None
    assert judged_offline_session(
        "local", True, False, True) == "offline_local"
    assert judged_meeting_capture(
        "device_audio", True, "local", "local", "local") is not None
    assert judged_secret_sync(
        "github", "staging", True, True, 1, True) == "run_secret_sync"
    assert judged_step_visibility(
        "tool", "hidden", True, True) is not None
    assert judged_local_index_claim(
        True, True, True, "lexical_local", False, False, True,
        "public_source") == "indexed_local"
    assert judged_document_conversion(
        "pdf", "local_file", True, False, "none", False, False,
        "json", False) is not None
    pol = [{"source": "a", "destination": "b", "protocol": "tcp",
            "ports": [443], "enabled": True}]
    assert judged_overlay_peer_access(
        "a", "b", "tcp", 443, pol, True) == "allow_policy"
    assert confluence_text_or_raise(" hi ", "x") == "hi"
    assert ntn_text_or_raise(" hi ", "x") == "hi"
    assert ms_text_or_raise(" hi ", "x") == "hi"
    assert command_fields_or_none(
        "go", "d", lambda: None, ["run"], "cat")["name"] == "go"
    assert render_judged_template(
        "hi {name}", {"name": "x"}) == "hi x"
    assert timeout_or_default("3", 5.0, 1.0, 9.0) == 3.0
