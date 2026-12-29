"""React Native audit guard: native module admission judgement."""
from src.common.companion_value import (
    judged_native_module_admission,
    native_module_may_load,
)

GOOD = dict(module="JarvisFiles", spec_typed=True, arch="new",
            lazy=True, effect="read", permission_declared=True)


def test_typed_new_arch_lazy_module_loads():
    assert judged_native_module_admission(**GOOD) == "allow_module"
    assert native_module_may_load(**GOOD) is True


def test_untyped_or_legacy_or_eager_refused_by_name():
    cases = [
        (dict(spec_typed=False), "refuse_untyped_spec"),
        (dict(arch="legacy_bridge"), "refuse_legacy_bridge"),
        (dict(lazy=False), "refuse_eager_load"),
        (dict(permission_declared=False), "refuse_undeclared_permission"),
        (dict(effect="sensitive"), "refuse_sensitive_needs_approval"),
    ]
    for over, verdict in cases:
        kw = dict(GOOD, **over)
        assert judged_native_module_admission(**kw) == verdict
        assert native_module_may_load(**kw) is False


def test_write_effect_with_permission_loads():
    kw = dict(GOOD, effect="write")
    assert judged_native_module_admission(**kw) == "allow_module"


def test_garbage_reads_none_never_loads():
    bad = [
        dict(GOOD, module=None), dict(GOOD, module=""),
        dict(GOOD, module="jarvis files"), dict(GOOD, module="9Files"),
        dict(GOOD, spec_typed=1), dict(GOOD, spec_typed="true"),
        dict(GOOD, arch="turbo"), dict(GOOD, arch=None),
        dict(GOOD, lazy="yes"), dict(GOOD, effect="admin"),
        dict(GOOD, permission_declared=None),
        dict(GOOD, module="A" * 65),
    ]
    for kw in bad:
        assert judged_native_module_admission(**kw) is None
        assert native_module_may_load(**kw) is False
