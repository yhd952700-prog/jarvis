"""Kernel residual check c 20261228: identity/echo shapes."""
from types import SimpleNamespace as NS

import pytest

from src.common.kernel_value import (
    action_name_or_none, entry_fields_ok, judged_enforced_actions,
    kernel_name_or_none, lifecycle_state, safe_text,
)
from src.kernels import _registry as reg
from src.kernels._base import is_servable

S = "sk-" + "FAKEFAKEFAKE123456"
SPLIT = "s.k-" + "FAKEFAKE123456"


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(S)


def test_kernel_name_second_identity_refused():
    for name in ("agent:audit", "human/audit", "system:audit",
                 "null", "none", "undefined", "CON", "con.txt",
                 "audit.", "audit:ads", "../audit", "a/b",
                 "ａｕｄｉｔ", "AUDIT", "audit\u200b", "audit\u202e",
                 "audit\ue000", "audit\u0378", S, SPLIT,
                 "audit%3aads", "%2e%2e%2faudit"):
        assert kernel_name_or_none(name) is None, name
        assert reg.get_entry(name) is None, name
    assert kernel_name_or_none(EvilStr("audit")) is None
    assert kernel_name_or_none("audit") == "audit"
    assert kernel_name_or_none("café") == "café"
    assert kernel_name_or_none("内核") == "内核"
    assert reg.get_entry("audit") is not None


def test_action_name_shadow_refused():
    for name in ("ａｕｄｉｔ.run", "audit.r\u0435ad",
                 "audit.run\u200b", S + ".run"):
        assert action_name_or_none(name) is None, name
        assert judged_enforced_actions([name]) == ()
    assert action_name_or_none("capability.retire") == "capability.retire"
    assert action_name_or_none("thing.increment_2") == "thing.increment_2"


def test_fullwidth_lifecycle_same_gate():
    assert lifecycle_state("ｐａｕｓｅｄ") == "paused"
    assert lifecycle_state("ｓｔｏｐｐｅｄ") == "stopped"
    assert is_servable(NS(lifecycle="ｐａｕｓｅｄ")) is False
    assert lifecycle_state("paused\u200b") == ""
    assert lifecycle_state("p\u0430used") == ""


def test_safe_text_secret_never_echoes():
    for value in (S, SPLIT, "password=" + "hunter2fake",
                  RuntimeError(S), EvilStr("hello")):
        out = safe_text(value)
        assert S not in out and SPLIT not in out
        assert "hunter2fake" not in out
    assert safe_text("accessor boom") == "accessor boom"
    assert safe_text("内核未就绪") == "内核未就绪"


def test_entry_reason_and_var_judged():
    ok = lambda: None  # noqa: E731
    assert entry_fields_ok("audit", NS, None, "_global_x", ok, "")
    assert entry_fields_ok("audit", NS, None, None, ok, "只有工厂，没有单例")
    for reason in (S, SPLIT, "x" * 100000, EvilStr("r"),
                   "bad\u202ereason", "bad\ue000reason"):
        assert not entry_fields_ok("audit", NS, None, None, ok, reason)
    assert not entry_fields_ok(
        "audit", NS, None, EvilStr("_x"), ok, "")
    with pytest.raises(ValueError):
        reg.KernelEntry("agent:audit", NS, None, None, ok)
