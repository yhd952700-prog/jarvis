"""cluster69: for-of/iterator/Proxy.revocable extraction
in entry import count.

cluster68 counted tagged-template/Promise/callback/computed-
key extraction, but a for-of loop over a literal container
holding the callee (for (const r of [require]) r('./x'),
Object.values/Set/Map.values sources, destructured
Object.entries/Map entries), an iterator step
([require].values().next().value('./x'),
[require].entries().next().value[1], Set/Map/Object.entries
iterator forms) and Proxy.revocable(require, {}).proxy('./x')
still read 0. Lazy context, non-eager glob, a wrong iterator
slot and alias assignment stay uncounted.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_for_of_extraction():
    f = _module()._entry_static_imports
    assert f("for (const r of [require]) r('./x')") == 1
    assert f("for (const r of [require]) { r('./x'); }") == 1
    assert f("for (const r of Object.values({r: require}))"
             " r('./x')") == 1
    assert f("for (const r of new Set([require])) r('./x')") == 1
    assert f("for (const r of new Map([['r', require]])"
             ".values()) r('./x')") == 1
    assert f("for (const [k, r] of Object.entries"
             "({r: require})) r('./x')") == 1
    assert f("for (const [k, r] of new Map"
             "([['r', require]])) r('./x')") == 1
    assert f("for (let r of [define]) r(['./x'], () => {})") == 1
    assert f("for (const r of [require.context]) r('./d')") == 1


def test_iterator_and_revocable_extraction():
    f = _module()._entry_static_imports
    assert f("[require].values().next().value('./x')") == 1
    assert f("[require].entries().next().value[1]('./x')") == 1
    assert f("new Set([require]).entries().next()"
             ".value[0]('./x')") == 1
    assert f("new Set([require]).entries().next()"
             ".value[1]('./x')") == 1
    assert f("new Map([['r', require]]).entries().next()"
             ".value[1]('./x')") == 1
    assert f("Object.entries({r: require}).values().next()"
             ".value[1]('./x')") == 1
    assert f("Proxy.revocable(require, {}).proxy('./x')") == 1
    assert f("Proxy.revocable(define, {})"
             ".proxy(['./x'], () => {})") == 1
    assert f("Proxy.revocable(importScripts, {})"
             ".proxy('./x')") == 1


def test_lazy_wrong_slot_and_alias_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("for (const r of [require.context])"
             " r('./d', true, /x/, 'lazy')") == 0
    assert f("for (const r of [import.meta.glob])"
             " r('./x')") == 0
    assert f("for (const r of [import.meta.glob])"
             " r('./x', {eager: true})") == 1
    assert f("for (const r of [g]) r('./x')") == 0
    assert f("[require].entries().next().value[0]('./x')") == 0
    assert f("new Map([['r', require]]).entries().next()"
             ".value[0]('./x')") == 0
    assert f("Proxy.revocable(g, {}).proxy('./x')") == 0
    assert f("Proxy.revocable(require.context, {})"
             ".proxy('./d', 'lazy')") == 0
    assert f("const r = require; r('./x')") == 0
