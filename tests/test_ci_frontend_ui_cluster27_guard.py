"""cluster27: entity-encoded scheme + static import forms must count.

Earlier clusters counted tag attributes, dynamic import(), the
network APIs, form submission, assignment and JSON-block forms.
Still measured 0 against the 0 external budget: an entity-encoded
scheme letter (src="&#104;ttps://..." -- attribute values decode
entities before URL parsing) and a static import/export-from with
an external specifier (only the dynamic import() form counted).
The entry static-import budget likewise missed a comment between
require and its paren.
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


def test_entity_scheme_and_static_import_forms_count():
    fg = _module()
    cases = [
        '<script src="&#104;ttps://cdn.example/x.js"></script>',
        '<img src="&#x68;ttps://cdn.example/x.png">',
        ('<link href="&#104;&#116;&#116;&#112;&#115;'
         '://cdn.example/x.css">'),
        'import x from "https://cdn.example/x.js";',
        'import "https://cdn.example/x.js";',
        'export {x} from "https://cdn.example/x.js";',
        'export * from "//cdn.example/x.js";',
        'export * as ns from "https://cdn.example/x.js";',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    fg = _module()
    cases = [
        '<img src="&#104;ello.png">',
        'import x from "./local.js";',
        'export {x} from "./local.js";',
        'import("./lazy.js")',
        '<a href="https://example.com/">nav</a>',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 0, text


def test_entry_require_comment_gap_counts():
    fg = _module()
    assert fg._entry_static_imports(
        'const x = require /*c*/ ("./heavy");') == 1
    assert fg._entry_static_imports(
        'const x = require("./heavy");') == 1
