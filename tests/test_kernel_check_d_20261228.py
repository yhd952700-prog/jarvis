"""Kernel residual check d 20261228: edge identity, duplicate
registry rows, gap honesty, error echo shapes."""
from types import SimpleNamespace as NS

import pytest

from src.common.kernel_value import (
    action_name_or_none, entry_fields_ok, judged_enforced_actions,
    kernel_name_or_none, safe_text, spec_echo,
)
from src.kernels import _registry as reg
from src.kernels._base import (
    Kernel, KernelLifecycle, KernelStateError, assert_servable,
)

S = "sk-" + "FAKEFAKEFAKE123456"


def test_kernel_name_edge_injection_refused():
    for name in (".audit", "(audit)", "audit)", "-audit", "_audit",
                 "audit-", "audit_", "..audit", "audit..x",
                 "audit;rm", "audit|rm", "audit&x", "audit$x",
                 "audit#x", "audit@x", "audit!x", "audit~x",
                 "audit+x", "audit=x", "audit,x", "'audit'",
                 '"audit"', "audit x", "a..b"):
        assert kernel_name_or_none(name) is None, name
        assert reg.get_entry(name) is None, name
    assert kernel_name_or_none("audit") == "audit"
    assert kernel_name_or_none("café") == "café"
    assert kernel_name_or_none("内核") == "内核"
    assert kernel_name_or_none("my-kernel_2") == "my-kernel_2"


def test_action_name_segment_edge_refused():
    for name in (".capability.retire", "capability..retire",
                 "capability.retire.", "-capability.retire",
                 "capability.-retire", "capability.retire-",
                 "_capability.retire", "capability._retire",
                 "capability.retire_"):
        assert action_name_or_none(name) is None, name
        assert judged_enforced_actions([name]) == ()
    assert action_name_or_none("capability.retire") == "capability.retire"
    assert action_name_or_none("thing.increment_2") == "thing.increment_2"
    assert action_name_or_none("a1.b2_c-d") == "a1.b2_c-d"


def test_entry_target_and_var_judged():
    ok = lambda: None  # noqa: E731
    secret_cls = type(S, (), {})

    class EvilMeta(type):
        @property
        def __name__(cls):
            raise RuntimeError(S)

    class EvilCls(metaclass=EvilMeta):
        pass

    assert entry_fields_ok("audit", NS, None, "_global_x", ok, "")
    assert not entry_fields_ok("audit", secret_cls, None, None, ok, "")
    assert not entry_fields_ok("audit", EvilCls, None, None, ok, "")
    for var in ("__class__", "__dict__", "class", "x" * 500):
        assert not entry_fields_ok("audit", NS, None, var, ok, ""), var
    with pytest.raises(ValueError):
        reg.KernelEntry("audit", secret_cls, None, None, ok)


def test_registry_duplicate_first_wins_and_bounded(monkeypatch):
    first = NS(name="audit", accessor=lambda: None, reason="",
               target_class=NS)
    fake = NS(name="audit",
              accessor=lambda: NS(lifecycle="paused"),
              reason="", target_class=type("FakeAudit", (), {}))
    monkeypatch.setattr(reg, "KERNEL_ENTRIES", [first, fake])
    snap = reg.snapshot()
    assert snap["audit"]["has_instance"] is False
    assert snap["audit"]["target_class"] == "SimpleNamespace"
    for junk in ("audit", {"audit": first}, 42):
        monkeypatch.setattr(reg, "KERNEL_ENTRIES", junk)
        assert reg.snapshot() == {}
        assert reg.uninitialized_but_present() == []


def test_gap_string_uninitialized_visible(monkeypatch):
    inst = NS(lifecycle="uninitialized")
    entry = NS(name="audit", accessor=lambda: inst, reason="",
               target_class=NS)
    monkeypatch.setattr(reg, "KERNEL_ENTRIES", [entry])
    assert reg.uninitialized_but_present() == ["audit"]
    inst.lifecycle = "ｕｎｉｎｉｔｉａｌｉｚｅｄ"
    assert reg.uninitialized_but_present() == ["audit"]
    inst.lifecycle = KernelLifecycle.READY
    assert reg.uninitialized_but_present() == []


def test_pause_resume_error_never_echoes(monkeypatch):
    from src.dual_engine import kernels_transition_judgement as contract
    monkeypatch.setattr(
        contract, "judge",
        lambda *a, **kw: {"outcome": "refuse",
                          "target_state": "paused"})
    k = Kernel()
    k.lifecycle = S
    with pytest.raises(KernelStateError) as exc:
        k.pause()
    assert S not in str(exc.value)
    k.lifecycle = "x" * 100000
    with pytest.raises(KernelStateError) as exc:
        k.resume()
    assert len(str(exc.value)) < 200
    k.lifecycle = KernelLifecycle.PAUSED
    with pytest.raises(KernelStateError) as exc:
        k.pause()
    assert str(exc.value) == "cannot pause from KernelLifecycle.PAUSED"


def test_assert_servable_class_name_never_echoes():
    evil = type(S, (), {"lifecycle": KernelLifecycle.PAUSED})
    with pytest.raises(Exception) as exc:
        assert_servable(evil(), "op")
    assert S not in str(exc.value)
    with pytest.raises(Exception) as exc:
        assert_servable(NS(lifecycle="paused"), S)
    assert S not in str(exc.value)


def test_safe_text_whitespace_prefix_secret_and_spec_dedupe():
    assert S not in safe_text(" " * 9000 + S)
    assert S not in safe_text("\n" * 9000 + S)
    assert safe_text("accessor boom") == "accessor boom"
    assert len(safe_text("x" * 100000)) == 200
    assert spec_echo("HIGH,ｈｉｇｈ,HIGH") == "HIGH"
    assert spec_echo("capability.retire,capability.retire") == \
        "capability.retire"
