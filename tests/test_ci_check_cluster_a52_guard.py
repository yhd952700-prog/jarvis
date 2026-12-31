"""ci-check-cluster-a52: evil str hooks never run (manifest/fallback).

Probe (450 *_value modules, public single-arg faces, evil str/list
subclasses, 9398 calls): 178 hit faces. This batch is the
manifest/fallback/resilience family: isinstance(value, str) followed
by strip()/len()/iteration let an evil str subclass raise
RuntimeError out of judgement faces (house contract: garbage reads
None/[] or raises ValueError). Exact-type judgement keeps plain
values identical; subclasses read as garbage.
"""
import pytest

from src.common import fallback_value as fv
from src.common import manifest_value as mv
from src.common import resilience_value as rv


class EvilStr(str):
    def __len__(self):
        raise RuntimeError("evil-len")

    def __iter__(self):
        raise RuntimeError("evil-iter")

    def strip(self, *a):
        raise RuntimeError("evil-strip")


EVIL = EvilStr("x")


def test_manifest_evil_str_reads_none_or_empty():
    assert mv.clean_version(EVIL) is None
    assert mv.clean_sha256(EVIL) is None
    assert mv.clean_text(EVIL) is None
    assert mv.clean_hostname(EVIL) is None
    assert mv.clean_provider(EVIL) is None
    assert mv.declared_path_facts(EVIL) is None
    assert mv.clean_declared_rows(EVIL) == []
    assert mv.clean_declared_rows([" ok ", EVIL]) == ["ok"]
    assert mv.clean_requires(EVIL) == ([], True)
    assert mv.clean_requires([" ok ", EVIL]) == (["ok"], True)
    exc = ValueError(EVIL)
    assert mv.wrapper_exc_label(exc) == "ValueError"


def test_fallback_resilience_evil_str_fail_closed():
    for fn in (rv.name, rv.text, fv.reason, fv.label_or_none):
        try:
            out = fn(EVIL)
        except ValueError:
            continue
        assert out is None
    assert fv.model_ids_or_empty(EVIL) == []
    with pytest.raises(ValueError):
        fv.model_ids(EVIL)
    with pytest.raises(ValueError):
        fv.config_text(EVIL, "cfg")
    with pytest.raises(ValueError):
        fv.prompt(EVIL)
    with pytest.raises(ValueError):
        fv.metadata({EVIL: 1})
    assert rv.error_message(EVIL, "dflt") == "dflt"


def test_plain_values_unchanged():
    assert mv.clean_version("1.2.3") == "1.2.3"
    assert mv.clean_hostname("Example.COM") == "example.com"
    assert mv.clean_declared_rows(" perm ") == ["perm"]
    assert mv.clean_requires("perm") == (["perm"], False)
    assert fv.model_ids("m1") == ["m1"]
    assert fv.model_ids_or_empty(["m1", "m1"]) == ["m1"]
    assert fv.prompt(" hi ") == "hi"
    assert fv.metadata({"a": 1}) == {"a": 1}
    assert rv.name(" x ") == "x"
    assert rv.text("hi") == "hi"
