"""cluster32: srcdoc entity markup / Reflect.apply / bgFetch / ky.

fix20-27 and cluster23-31 counted attribute, assignment,
setAttribute, bracket, constructor, network-API, indirect
assignment and loader-by-name forms, but an <iframe srcdoc>
value is entity-decoded before the inner document loads and
the standard spelling encodes the markup itself
(srcdoc="&lt;img src=&quot;https://...&quot;&gt;"), so the raw
scan read no tag; Reflect.apply(fetch, window, [url]) calls
the network API with no call spelling on fetch itself;
backgroundFetch.fetch(id, url) fetches off-origin in the
background; ky is an HTTP client by name like axios and
$(sel).load(url) loads an HTML fragment like getScript;
legacy <isindex action> submits off-origin -- all measured 0
against the 0 external budget. Local forms stay uncounted and
the unencoded srcdoc spelling is not double-counted.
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


def test_srcdoc_entity_markup_counts():
    mod = _module()
    for text in (
            '<iframe srcdoc="&lt;img src=&quot;'
            'https://cdn.example/a.png&quot;&gt;"></iframe>',
            '<iframe srcdoc="&lt;script src=&quot;'
            'https://cdn.example/x.js&quot;&gt;'
            '&lt;/script&gt;"></iframe>',
            "<iframe srcdoc='&lt;img src=\""
            "https://cdn.example/a.png\"&gt;'></iframe>"):
        assert mod._external_load_count(text) == 1, text
    # Unencoded spelling already counted once, not twice.
    assert mod._external_load_count(
        '<iframe srcdoc="<img src=https://cdn.example/a.png>">'
        '</iframe>') == 1


def test_reflect_apply_and_background_fetch_count():
    mod = _module()
    for text in (
            'Reflect.apply(fetch,window,["https://cdn.example/x"])',
            'Reflect.apply(sendBeacon,navigator,'
            '["https://cdn.example/x"])',
            'registration.backgroundFetch.fetch("id",'
            '"https://cdn.example/x")',
            'bg.backgroundFetch["fetch"]("id",'
            '"https://cdn.example/x")'):
        assert mod._external_load_count(text) == 1, text


def test_ky_and_jquery_load_and_isindex_count():
    mod = _module()
    for text in (
            'ky("https://cdn.example/x")',
            'ky.get("https://cdn.example/x")',
            'ky.post("https://cdn.example/x",{json:{}})',
            '$("#x").load("https://cdn.example/x.html")',
            'jQuery("#x").load("https://cdn.example/x.html")',
            '<isindex action="https://cdn.example/search">'):
        assert mod._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    mod = _module()
    for text in (
            '<iframe srcdoc="&lt;img src=&quot;/a.png&quot;&gt;">'
            '</iframe>',
            'Reflect.apply(fetch,window,["/v1/x"])',
            'registration.backgroundFetch.fetch("id","/x")',
            'ky("/v1/x")',
            'ky.get("/v1/x")',
            '$("#x").load("/x.html")',
            '<isindex action="/search">',
            '<a href="https://cdn.example/page">nav</a>'):
        assert mod._external_load_count(text) == 0, text
