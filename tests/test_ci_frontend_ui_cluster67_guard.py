"""cluster67: IIFE-parameter-bound callee in entry import count.

cluster66 counted optional-chain/array-transform/Set-Map
callback/generator/Proxy/WeakRef extraction, but a callee
bound through an immediately-invoked literal parameter still
read 0: plain ((r) => r('./x'))(require), destructured
(({r}) => r('./x'))({r: require}), rest/arguments forms and
a default parameter called in the body. A with-statement
binding, a Proxy get trap returning the callee, an array
.with/.fill extraction, and the Node-internal loaders
module.constructor._load / process.dlopen read 0 too. Lazy
context, non-eager glob, a wrong destructured key and alias
assignment stay uncounted.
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


def test_iife_parameter_binding():
    f = _module()._entry_static_imports
    assert f("((r) => r('./x'))(require)") == 1
    assert f("(function (r) { r('./x'); })(require)") == 1
    assert f("((r = require) => r('./x'))()") == 1
    assert f("(({r}) => r('./x'))({r: require})") == 1
    assert f("(({r: q}) => q('./x'))({r: require})") == 1
    assert f("(([r]) => r('./x'))([require])") == 1
    assert f("((...a) => a[0]('./x'))(require)") == 1
    assert f("(function () { arguments[0]('./x'); })(require)") == 1
    assert f("((r) => r(['./a', './b']))(define)") == 2


def test_with_proxy_array_and_node_internal():
    f = _module()._entry_static_imports
    assert f("with ({r: require}) r('./x')") == 1
    assert f("new Proxy({}, {get: () => require}).r('./x')") == 1
    assert f("new Proxy({}, {get() { return require; }}).r('./x')") == 1
    assert f("[require].with(0, require)[0]('./x')") == 1
    assert f("Array(1).fill(require)[0]('./x')") == 1
    assert f("[g].fill(require)[0]('./x')") == 1
    assert f("module.constructor._load('./x')") == 1
    assert f("process.dlopen(module, './x.node')") == 1


def test_lazy_and_alias_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("((r) => r('./d', 'lazy'))(require.context)") == 0
    assert f("((r) => r('./x'))(import.meta.glob)") == 0
    assert f("((r) => r('./x', {eager: true}))(import.meta.glob)") == 1
    assert f("(({r}) => r('./x'))({q: require})") == 0
    assert f("const r = require; r('./x')") == 0
