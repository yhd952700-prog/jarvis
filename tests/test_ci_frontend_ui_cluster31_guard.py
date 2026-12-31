"""cluster31: indirect assignment / loader-by-name / legacy attrs.

fix20-26 and cluster23-30 counted attribute, assignment,
setAttribute, bracket, constructor and network-API forms, but
Reflect.set(img, "src", url), Object.defineProperty(img, "src",
{value: url}) / defineProperties({src: {value: url}}) set the
same loading property with no assignment spelling; $.getScript /
$.getJSON load by name like axios (bare $.ajax/$.get stay
uncounted, generic verbs); an AMD define/require/requirejs
dependency array with an external entry loads that module
off-origin; legacy <bgsound src>, <mglyph src>, <menuitem>/
<command> icon= and a .serviceURI= endpoint assignment load or
connect off-origin -- all measured 0 against the 0 external
budget. Local forms, citation/metadata attributes (cite,
longdesc, profile) and navigation stay uncounted.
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


def test_indirect_assignment_counts():
    mod = _module()
    for text in (
            'Reflect.set(img,"src","https://cdn.example/a.png")',
            "Reflect.set(link,'href','https://cdn.example/x.css')",
            'Object.defineProperty(img,"src",'
            '{value:"https://cdn.example/a.png"})',
            'Object.defineProperty(img,"src",'
            '{writable:true,value:"https://cdn.example/a.png"})',
            'Object.defineProperties(img,'
            '{src:{value:"https://cdn.example/a.png"}})'):
        assert mod._external_load_count(text) == 1, text


def test_loader_by_name_and_amd_count():
    mod = _module()
    for text in (
            '$.getScript("https://cdn.example/x.js")',
            'jQuery.getJSON("https://cdn.example/x.json")',
            'define(["https://cdn.example/m.js"],function(){})',
            'define("name",["https://cdn.example/m.js"],function(){})',
            'requirejs(["https://cdn.example/m.js"],function(){})',
            'require(["https://cdn.example/m.js"],function(){})'):
        assert mod._external_load_count(text) == 1, text
    assert mod._external_load_count(
        'define(["https://cdn.example/a.js",'
        '"https://cdn.example/b.js"],function(){})') == 2


def test_legacy_load_attrs_count():
    mod = _module()
    for text in (
            '<bgsound src="https://cdn.example/a.mp3">',
            '<mglyph src="https://cdn.example/g.png"/>',
            '<menuitem icon="https://cdn.example/i.png">',
            '<command icon="https://cdn.example/i.png">',
            'rec.serviceURI="https://cdn.example/asr"'):
        assert mod._external_load_count(text) == 1, text


def test_local_and_metadata_stay_uncounted():
    mod = _module()
    for text in (
            'Reflect.set(img,"src","/a.png")',
            'Object.defineProperty(img,"src",{value:"/a.png"})',
            '$.getScript("/x.js")',
            'define(["./local.js"],function(){})',
            '<bgsound src="/a.mp3">',
            '<blockquote cite="https://cdn.example/q">x</blockquote>',
            '<img longdesc="https://cdn.example/d" src="/a.png">',
            '<head profile="https://cdn.example/p">',
            '$.ajax({url:"https://cdn.example/x"})'):
        assert mod._external_load_count(text) == 0, text
