"""fix38 守卫：CSS-in-JS（style 赋值/cssText/setProperty/
setAttribute style/animate/replaceSync）、标记串括号与 Reflect
赋值及 createContextualFragment、逻辑赋值、optional chaining、
self/top.open、括号/方括号构造器与 Reflect.construct、
defineProperty 值、方括号/反引号 setAttribute、
import.meta.resolve/require.resolve、new URL 其他 base、
Response.redirect/clients.openWindow/client.navigate/
navigator.share、template script、param href/image/jnlp_href、
itemprop logo/downloadUrl、SVG 呈现属性 url()、JSON-LD
url/target、manifest tab_strip 本地悬空。"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_frontend_guardrails",
        ROOT / "scripts" / "check_frontend_guardrails.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tree(base: Path, html: str, files=None, manifest_extra=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    manifest = {"start_url": "/ui2/", "scope": "/ui2/",
                "icons": [{"src": "icons/icon-192.png"}]}
    if manifest_extra:
        manifest.update(manifest_extra)
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"page.html": b"x", "pic.png": b"x", "mod.js": b"x",
              "style.css": b"x", "sprite.svg": b"x",
              "cursor.cur": b"x", "app.jnlp": b"x",
              "splash.gif": b"x", "bundle.zip": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        "<script>el.style.backgroundImage = 'url(pic.png)';"
        "el.style.cssText = 'background:url(pic.png)';"
        "el.style.setProperty('--x', 'url(pic.png)');"
        "el.setAttribute('style', 'background:url(pic.png)');"
        "el.animate([{backgroundImage: 'url(pic.png)'}], 1000);"
        "sheet.replaceSync('.a{background:url(pic.png)}');"
        "el['innerHTML'] = '<img src=\"pic.png\">';"
        "Reflect.set(el, 'innerHTML', '<img src=\"pic.png\">');"
        "range.createContextualFragment('<img src=\"pic.png\">');"
        "img.src ||= 'pic.png'; location.href ??= 'page.html';"
        "navigator.serviceWorker?.register('mod.js');"
        "window?.open('page.html'); self.open('page.html');"
        "top.open('page.html'); parent.open('page.html');"
        "new (window.Worker)('mod.js');"
        "new window['Worker']('mod.js');"
        "Reflect.construct(Worker, ['mod.js']);"
        "Object.defineProperty(img, 'src', {value: 'pic.png'});"
        "Object.defineProperties(img, {src: {value: 'pic.png'}});"
        "el['setAttribute']('src', 'pic.png');"
        "el.setAttribute(`src`, 'pic.png');"
        "import.meta.resolve('./mod.js');"
        "require.resolve('./mod.js');"
        "new URL('pic.png', document.baseURI);"
        "Response.redirect('page.html');"
        "clients.openWindow('page.html');"
        "client.navigate('page.html');"
        "navigator.share({url: 'page.html'});"
        'fetch("./api/items");</script>'
        '<script type="text/template"><img src="pic.png"></script>'
        '<object><param name="href" value="page.html"></object>'
        '<applet><param name="image" value="splash.gif"></applet>'
        '<object><param name="jnlp_href" value="app.jnlp"></object>'
        '<meta itemprop="downloadUrl" content="bundle.zip">'
        '<meta itemprop="logo" content="pic.png">'
        '<svg><rect fill="url(sprite.svg#g)" '
        'clip-path="url(sprite.svg#c)"/></svg>'
        '<div cursor="url(cursor.cur),auto"></div>'
        '<script type="application/ld+json">'
        '{"url": "page.html", "potentialAction": '
        '{"target": "page.html?q={q}"}}</script>')
    ui2 = _tree(tmp_path, html, GOOD_FILES, {
        "tab_strip": {"home_tab": {"url": "page.html"}}})
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        "<script>el.style.backgroundImage='url(gone.png)'</script>",
        "<script>el.style.cssText='background:url(gone.png)'</script>",
        "<script>el.style.setProperty('--x','url(gone.png)')</script>",
        "<script>el.setAttribute('style',"
        "'background:url(gone.png)')</script>",
        "<script>el.animate([{backgroundImage:'url(gone.png)'}],"
        "1000)</script>",
        "<script>sheet.replaceSync('.a{background:url(gone.png)}')"
        "</script>",
        "<script>el['innerHTML']='<img src=\"gone.png\">'</script>",
        "<script>Reflect.set(el,'innerHTML',"
        "'<img src=\"gone.png\">')</script>",
        "<script>range.createContextualFragment("
        "'<img src=\"gone.png\">')</script>",
        "<script>img.src ||= 'gone.png'</script>",
        "<script>location.href ??= 'gone.html'</script>",
        "<script>navigator.serviceWorker?.register('gone.js')"
        "</script>",
        "<script>window?.open('gone.html')</script>",
        "<script>self.open('gone.html')</script>",
        "<script>top.open('gone.html')</script>",
        "<script>new (window.Worker)('gone.js')</script>",
        "<script>new window['Worker']('gone.js')</script>",
        "<script>Reflect.construct(Worker,['gone.js'])</script>",
        "<script>Object.defineProperty(img,'src',"
        "{value:'gone.png'})</script>",
        "<script>Object.defineProperties(img,"
        "{src:{value:'gone.png'}})</script>",
        "<script>el['setAttribute']('src','gone.png')</script>",
        "<script>el.setAttribute(`src`,'gone.png')</script>",
        "<script type='module'>import.meta.resolve('./gone.js')"
        "</script>",
        "<script>require.resolve('./gone.js')</script>",
        "<script>new URL('gone.png',document.baseURI)</script>",
        "<script>Response.redirect('gone.html')</script>",
        "<script>clients.openWindow('gone.html')</script>",
        "<script>client.navigate('gone.html')</script>",
        "<script>navigator.share({url:'gone.html'})</script>",
        "<script type='text/template'><img src='gone.png'></script>",
        "<script type='text/x-handlebars-template'>"
        "<img src='gone.png'></script>",
        "<object><param name='href' value='gone.html'></object>",
        "<applet><param name='image' value='gone.gif'></applet>",
        "<object><param name='jnlp_href' value='gone.jnlp'>"
        "</object>",
        "<meta itemprop='downloadUrl' content='gone.zip'>",
        "<meta itemprop='logo' content='gone.png'>",
        "<svg><rect fill='url(gone.svg#g)'/></svg>",
        "<svg><rect clip-path='url(gone.svg#c)'/></svg>",
        "<div cursor='url(gone.cur),auto'></div>",
        '<script type="application/ld+json">'
        '{"url":"gone.html"}</script>',
        '<script type="application/ld+json">'
        '{"potentialAction":{"target":"gone.html?q={q}"}}</script>',
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / str(i), BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert problems, form
    ui2 = _tree(tmp_path / "m0", BASE, GOOD_FILES, {
        "tab_strip": {"home_tab": {"url": "gone.html"}}})
    assert guard.check_ui2(ui2)
