"""factory-check guards: kernel/plugin/upgrade/storage factory shapes."""
import pytest

SECRET = {"api_key": "SECRET"}


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("SECRET-hook")
    __hash__ = str.__hash__


def test_context_factory_judges_scope_and_mechanism():
    from src.kernels.context import (
        AttentionMechanism, ContextInput, ContextInputType,
        create_context_kernel)
    for bad in ("L99", SECRET, ["L1"], EvilStr("L1"), None, 1):
        with pytest.raises(ValueError) as exc:
            create_context_kernel(scope=bad)
        assert "SECRET" not in str(exc.value)
    for bad in ("bogus", SECRET, EvilStr("hybrid"), None):
        with pytest.raises(ValueError):
            create_context_kernel(mechanism=bad)
    k = create_context_kernel(mechanism="uniform", scope="L2")
    assert k.mechanism is AttentionMechanism.UNIFORM and k.scope == "L2"
    with pytest.raises(ValueError):
        k.set_scope(SECRET)
    with pytest.raises(ValueError):
        k.set_scope(EvilStr("L1"))
    k.set_scope("L3")
    assert k.scope == "L3"
    # tampered mechanism/scope never crash or ride the bundle
    k.mechanism = SECRET
    with pytest.raises(ValueError):
        k.compress([ContextInput(type=ContextInputType.GOAL, source="s")])


def test_context_inputs_judged():
    from src.kernels.context import (
        ContextInput, ContextInputType, ContextKernel)
    k = ContextKernel()
    for bad in ("x", SECRET, None, 1):
        with pytest.raises(ValueError):
            k.add_input(bad)
    with pytest.raises(ValueError):
        k.add_input(ContextInput(type=SECRET, source="s"))
    with pytest.raises(ValueError):
        k.compress("goal")
    with pytest.raises(ValueError):
        k.compress([SECRET])
    out = k.compress([ContextInput(
        type=ContextInputType.GOAL, source="s", data=1,
        correlation_id=SECRET)])
    assert out.correlation_ids == []
    assert "SECRET" not in repr(out.compressed)


def test_execution_factory_judges_scope_first():
    from src.kernels.execution import create_execution_engine
    for bad in ("L99", SECRET, EvilStr("L1")):
        with pytest.raises(ValueError) as exc:
            create_execution_engine(scope=bad)
        assert "SECRET" not in str(exc.value)


def test_plugin_factory_honest_not_attribute_error():
    from src.plugins.base import PluginLoadError, PluginMetadata, create_plugin
    meta = PluginMetadata(name="n", version="1")
    with pytest.raises(PluginLoadError):
        create_plugin("anything", meta)
    with pytest.raises(PluginLoadError):
        create_plugin(SECRET, meta)
    with pytest.raises(PluginLoadError):
        create_plugin("anything", SECRET)


def test_upgrade_build_source_judges_shapes(tmp_path):
    from src.upgrade.errors import ManifestError
    from src.upgrade.sources import build_source
    for kwargs in (
        {"release_dir": SECRET},
        {"manifest_path": ["x"]},
        {"manifest_url": SECRET},
        {"manifest_url": "https://example.com/m.json", "timeout": "x"},
        {"manifest_url": "https://example.com/m.json", "timeout": -5},
        {"manifest_url": "https://example.com/m.json", "timeout": True},
        {"manifest_url": "https://example.com/m.json",
         "manifest_sha256": SECRET},
        {"manifest_url": "https://example.com/m.json",
         "manifest_sha256": "zz"},
    ):
        with pytest.raises(ManifestError) as exc:
            build_source(**kwargs)
        assert "SECRET" not in str(exc.value)
    assert build_source() is None
    src = build_source(manifest_url="https://example.com/m.json",
                       timeout=5, manifest_sha256="a" * 64)
    assert src.timeout == 5.0
    assert build_source(release_dir=str(tmp_path)) is not None


def test_storage_factory_judges_type_and_kwargs():
    from src.storage.backends import create_backend
    with pytest.raises(ValueError):
        create_backend(EvilStr("in_memory"))
    with pytest.raises(ValueError):
        create_backend("in_memory", bogus=SECRET)
    with pytest.raises(ValueError):
        create_backend("json_file", bogus=1)
    assert create_backend("in_memory") is not None
