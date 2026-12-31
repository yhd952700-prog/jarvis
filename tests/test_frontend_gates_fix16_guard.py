"""fix16: visual gate parameters/coverage must not silently weaken.

manifest.json is a committed file and compare_to_baseline trusted it
verbatim: delta=255 makes even black-vs-white diff ratio 0 (delta was
pinned nowhere), threshold could rise, and deleting a scene or its
click_text silently dropped coverage while the gate stayed green.
The gate itself must now fail closed: threshold<=0.001, delta<=8,
the dual empty+create scenes present unaltered, files==scenes.
"""
import copy
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "frontend/gates/visual-baseline/manifest.json"


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _shipped():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_shipped_manifest_validates_clean():
    assert _module().validate_manifest(_shipped()) == []


def test_weakened_parameters_fail_closed():
    mod = _module()
    for mutate in (
            lambda m: m.update(delta=255),
            lambda m: m.update(delta=9),
            lambda m: m.update(delta=True),
            lambda m: m.update(threshold=1.0),
            lambda m: m.update(threshold=0),
            lambda m: m.update(threshold="0.001"),
    ):
        manifest = _shipped()
        mutate(manifest)
        assert mod.validate_manifest(manifest), manifest


def test_dropped_coverage_fails_closed():
    mod = _module()
    dropped = _shipped()
    dropped["scenes"] = [s for s in dropped["scenes"]
                         if s["name"] != "mobile390-create"]
    del dropped["files"]["mobile390-create.png"]
    assert any("mobile390-create" in f
               for f in mod.validate_manifest(dropped))

    no_click = _shipped()
    for scene in no_click["scenes"]:
        scene.pop("click_text", None)
    assert mod.validate_manifest(no_click)

    shrunk = _shipped()
    shrunk["scenes"][0]["width"] = 800
    assert mod.validate_manifest(shrunk)

    dup = _shipped()
    dup["scenes"].append(copy.deepcopy(dup["scenes"][0]))
    assert mod.validate_manifest(dup)
