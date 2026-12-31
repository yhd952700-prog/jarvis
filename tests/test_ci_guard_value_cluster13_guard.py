"""guard/value cluster13: non-*_value common judgement faces exact-type.

Probe of src/common non-value modules found 17 evil-subclass crash
faces across 12 functions (audio_tag/batch_result/expiry/
http_headers/install_manifest/text_table); exact-type entry guards
fail closed, benign exact types keep legacy behaviour.
"""
import pytest

from src.common.audio_tag import audio_tag_summary
from src.common.batch_result import (
    batch_calls_or_raise, batch_ids_or_raise, make_item, summarize,
    summary_text)
from src.common.expiry import (
    epoch_expired, epoch_not_yet_valid, finite_epoch, finite_ttl,
    iso_expired)
from src.common.http_headers import (
    HttpHeadersError, headers_from_mapping_or_pairs)
from src.common.install_manifest import (
    InstallManifestError, manifest_digest, short_sha)
from src.common.text_table import TextTableError, render_record_table


class ES(str):
    def __bool__(self): raise RuntimeError("evil")
    __eq__ = lambda s, o: (_ for _ in ()).throw(RuntimeError("evil"))
    __hash__ = str.__hash__
    def strip(self, *a, **k): raise RuntimeError("evil")


class ED(dict):
    def get(self, *a, **k): raise RuntimeError("evil")
    def __iter__(self): raise RuntimeError("evil")
    def __len__(self): raise RuntimeError("evil")
    def __bool__(self): raise RuntimeError("evil")


class EL(list):
    def __iter__(self): raise RuntimeError("evil")
    def __len__(self): raise RuntimeError("evil")
    def __bool__(self): raise RuntimeError("evil")


class EI(int):
    def __bool__(self): raise RuntimeError("evil")
    __eq__ = lambda s, o: (_ for _ in ()).throw(RuntimeError("evil"))
    __hash__ = int.__hash__
    def __float__(self): raise RuntimeError("evil")


class EB(bytes):
    def __bool__(self): raise RuntimeError("evil")


def test_evil_subclasses_fail_closed():
    assert audio_tag_summary(EB(b"x")) is None
    assert audio_tag_summary(b"") is None
    for fn, arg in [(summarize, EL()), (batch_ids_or_raise, EL()),
                    (summary_text, ED())]:
        with pytest.raises(ValueError):
            fn(arg)
    with pytest.raises(ValueError):
        summarize([ED(id=1, status="ok")])
    with pytest.raises(ValueError):
        summarize([{"id": EI(1), "status": "ok"}])
    with pytest.raises(ValueError):
        make_item(1, ES("ok"))
    with pytest.raises(ValueError):
        batch_calls_or_raise([("tool", ED())])
    assert finite_epoch(EI(3)) is None
    assert finite_ttl(ES("123")) is None
    assert epoch_expired(EI(3)) is True
    assert epoch_not_yet_valid(EI(0)) is True
    assert epoch_not_yet_valid(ES("0")) is True
    assert iso_expired(ES("2999-01-01T00:00:00Z")) is True
    # Dict subclass: hooks never run, real content read via
    # dict.items (a32/header-check authority); fabricated
    # items() headers must not appear.
    assert headers_from_mapping_or_pairs(
        ED(**{"X-A": "1"})).get("x-a") == "1"
    assert headers_from_mapping_or_pairs(ED()).get(
        "authorization") is None
    with pytest.raises(InstallManifestError):
        manifest_digest(EL())
    assert short_sha(ES("abcdef0123456789")) == ""
    for arg in (EL(), ED(), ES("x"), EI(1), EB(b"x")):
        with pytest.raises(TextTableError):
            render_record_table(arg)
    with pytest.raises(TextTableError):
        render_record_table([{ES("a"): 1}])


def test_benign_exact_types_preserved():
    result = summarize([{"id": 1, "status": "ok"},
                        {"id": "b", "status": "error",
                         "error": "boom", "retryable": True}])
    assert result["status"] == "partial" and result["total"] == 2
    assert "成功 1" in summary_text(result)
    assert batch_ids_or_raise([1, "x"]) == [1, "x"]
    assert batch_calls_or_raise([("tool", {"a": 1})]) == [("tool", {"a": 1})]
    assert make_item(1, "ok")["status"] == "ok"
    headers = headers_from_mapping_or_pairs({"X-A": "1"})
    assert headers.get("x-a") == "1"
    assert headers_from_mapping_or_pairs([("X-B", "2")]).get("x-b") == "2"
    with pytest.raises(InstallManifestError):
        manifest_digest([])  # empty list legacy-invalid
    assert short_sha("abcdef0123456789") == "abcdef012345"
    # expiry malformed exact types stay fail-closed
    assert finite_epoch("not-a-number") is None
    assert epoch_expired("bad") is True
