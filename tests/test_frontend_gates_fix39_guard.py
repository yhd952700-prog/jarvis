"""fix39 守卫：DOM 标记写入（setHTML/setHTMLUnsafe/
parseHTMLUnsafe/execCommand insertHTML/srcdoc 赋值与
setAttribute/jQuery 标记方法/$.parseHTML/lit html``）、
Object.assign 与 jQuery attr/prop/css setter、样式表 JS
（insertRule/addRule/sheet.replace/registerProperty/
KeyframeEffect/方括号 setProperty）、meta 应用链接
（og:url/twitter:url/al:*/apple-itunes-app/itemprop
url/sameAs）、param pluginurl/splashscreensource/
valuetype=ref、懒加载 data-*、JSON-LD sameAs/
documentation/license 与媒体嵌套、按名资产加载器
（lottie/Rive/Howl/PDFObject/swfobject/Unity/Phaser/
PIXI/TextureLoader/CreateJS/videojs/jwplayer/dash/
shaka/loadModule/System 与 RequireJS config）、
PaymentRequest/FedCM/FederatedCredential、open 间接
调用、manifest developer/homepage_url/related 本地悬空。"""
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
              "style.css": b"x", "movie.mp4": b"x",
              "movie.mpd": b"x", "anim.json": b"x",
              "app.riv": b"x", "sound.mp3": b"x",
              "doc.pdf": b"x", "movie.swf": b"x",
              "app.data": b"x", "app.wasm": b"x",
              "bundle.zip": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = BASE + (
        "<script>el.setHTML('<img src=\"pic.png\">');"
        "el.setHTMLUnsafe('<img src=\"pic.png\">');"
        "Document.parseHTMLUnsafe('<img src=\"pic.png\">');"
        "document.execCommand('insertHTML',false,"
        "'<img src=\"pic.png\">');"
        "frame.srcdoc='<img src=\"pic.png\">';"
        "frame.setAttribute('srcdoc','<img src=\"pic.png\">');"
        "Object.assign(img,{src:'pic.png'});"
        "Object.assign(img,{srcset:'pic.png 1x'});"
        "Object.assign(el.style,{backgroundImage:'url(pic.png)'});"
        "sheet.insertRule('.a{background:url(pic.png)}');"
        "sheet.addRule('.a','background:url(pic.png)');"
        "sheet.replace('.a{background:url(pic.png)}');"
        "CSS.registerProperty({name:'--x',syntax:'<url>',"
        "initialValue:'url(pic.png)'});"
        "new KeyframeEffect(el,[{backgroundImage:'url(pic.png)'}]);"
        "el.style['setProperty']('--x','url(pic.png)');"
        "$('img').attr('src','pic.png');"
        "$('img').prop({src:'pic.png'});"
        "$('#x').css('background-image','url(pic.png)');"
        "$('#x').css({backgroundImage:'url(pic.png)'});"
        "$('#x').html('<img src=\"pic.png\">');"
        "$('#x').append('<img src=\"pic.png\">');"
        "$.parseHTML('<img src=\"pic.png\">');"
        "lottie.loadAnimation({path:'anim.json'});"
        "new Rive({src:'app.riv'});"
        "new Howl({src:['sound.mp3']});"
        "PDFObject.embed('doc.pdf','#el');"
        "swfobject.embedSWF('movie.swf','el',1,1,'9');"
        "createUnityInstance(c,{dataUrl:'app.data',"
        "frameworkUrl:'mod.js',codeUrl:'app.wasm'});"
        "this.load.image('k','pic.png');"
        "PIXI.Assets.load('pic.png');"
        "new THREE.TextureLoader().load('pic.png');"
        "queue.loadFile('pic.png');"
        "queue.loadManifest([{src:'pic.png'}]);"
        "player.src({src:'movie.mp4'});"
        "jwplayer('el').setup({file:'movie.mp4'});"
        "dash.initialize(v,'movie.mpd',true);"
        "shakaPlayer.load('movie.mpd');"
        "workbox.loadModule('mod.js');"
        "System.config({map:{app:'mod.js'}});"
        "requirejs.config({paths:{app:'mod'}});"
        "new PaymentRequest([{supportedMethods:'basic-card'},"
        "{supportedMethods:'page.html'}],{});"
        "navigator.credentials.get({identity:{providers:"
        "[{configURL:'anim.json'}]}});"
        "new FederatedCredential({id:'x',provider:'page.html'});"
        "open.call(window,'page.html');"
        "window.open.bind(null,'page.html')();"
        "Reflect.apply(window.open,window,['page.html']);"
        'fetch("./api/items");</script>'
        "<script type='module'>const t=html`<img src=\"pic.png\">`"
        "</script>"
        '<meta property="og:url" content="page.html">'
        '<meta name="twitter:url" content="page.html">'
        '<meta property="al:ios:url" content="page.html">'
        '<meta name="apple-itunes-app" '
        'content="app-id=123, app-argument=page.html">'
        '<meta itemprop="url" content="page.html">'
        '<meta itemprop="sameAs" content="page.html">'
        '<object><param name="pluginurl" value="bundle.zip">'
        '</object>'
        '<object><param name="splashscreensource" '
        'value="page.html"></object>'
        '<object><param name="x" valuetype="ref" '
        'value="bundle.zip"></object>'
        '<img data-bg="pic.png"><img data-original="pic.png">'
        '<div data-video="movie.mp4"></div>'
        '<div data-download="bundle.zip"></div>'
        '<script type="application/ld+json">'
        '{"sameAs":"page.html","license":"MIT",'
        '"documentation":"page.html",'
        '"image":{"url":"pic.png",'
        '"thumbnail":{"url":"pic.png"}}}</script>')
    ui2 = _tree(tmp_path, html, GOOD_FILES, {
        "developer": {"url": "page.html"},
        "homepage_url": "page.html",
        "related_applications": [
            {"platform": "web", "url": "page.html"}]})
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    forms = [
        "<script>el.setHTML('<img src=\"gone.png\">')</script>",
        "<script>el.setHTMLUnsafe('<img src=\"gone.png\">')"
        "</script>",
        "<script>Document.parseHTMLUnsafe("
        "'<img src=\"gone.png\">')</script>",
        "<script>document.execCommand('insertHTML',false,"
        "'<img src=\"gone.png\">')</script>",
        "<script>frame.srcdoc='<img src=\"gone.png\">'</script>",
        "<script>frame.setAttribute('srcdoc',"
        "'<img src=\"gone.png\">')</script>",
        "<script>Object.assign(img,{src:'gone.png'})</script>",
        "<script>Object.assign(img,{srcset:'gone.png 1x'})"
        "</script>",
        "<script>Object.assign(el.style,"
        "{backgroundImage:'url(gone.png)'})</script>",
        "<script>sheet.insertRule('.a{background:url(gone.png)}')"
        "</script>",
        "<script>sheet.addRule('.a','background:url(gone.png)')"
        "</script>",
        "<script>sheet.replace('.a{background:url(gone.png)}')"
        "</script>",
        "<script>CSS.registerProperty({name:'--x',"
        "syntax:'<url>',initialValue:'url(gone.png)'})</script>",
        "<script>new KeyframeEffect(el,"
        "[{backgroundImage:'url(gone.png)'}])</script>",
        "<script>el.style['setProperty']('--x','url(gone.png)')"
        "</script>",
        "<script>$('img').attr('src','gone.png')</script>",
        "<script>$('img').prop('src','gone.png')</script>",
        "<script>$('img').attr({src:'gone.png'})</script>",
        "<script>$('#x').css('background-image',"
        "'url(gone.png)')</script>",
        "<script>$('#x').css({backgroundImage:'url(gone.png)'})"
        "</script>",
        "<script>$('#x').html('<img src=\"gone.png\">')</script>",
        "<script>$('#x').append('<img src=\"gone.png\">')"
        "</script>",
        "<script>$('#x').before('<img src=\"gone.png\">')"
        "</script>",
        "<script>$.parseHTML('<img src=\"gone.png\">')</script>",
        "<script type='module'>const t=html`<img src=\"gone.png\">`"
        "</script>",
        '<meta property="og:url" content="gone.html">',
        '<meta name="twitter:url" content="gone.html">',
        '<meta property="al:ios:url" content="gone.html">',
        '<meta property="al:web:url" content="gone.html">',
        '<meta name="apple-itunes-app" '
        'content="app-id=123, app-argument=gone.html">',
        '<meta itemprop="url" content="gone.html">',
        '<meta itemprop="sameAs" content="gone.html">',
        '<object><param name="pluginurl" value="gone.jar">'
        '</object>',
        '<object><param name="splashscreensource" '
        'value="gone.xaml"></object>',
        '<object><param name="x" valuetype="ref" '
        'value="gone.dat"></object>',
        '<img data-bg="gone.png">',
        '<img data-original="gone.png">',
        '<img data-lazy="gone.png">',
        '<div data-image="gone.png"></div>',
        '<div data-thumb="gone.png"></div>',
        '<div data-video="gone.mp4"></div>',
        '<div data-download="gone.zip"></div>',
        '<script type="application/ld+json">'
        '{"sameAs":"gone.html"}</script>',
        '<script type="application/ld+json">'
        '{"documentation":"gone.html"}</script>',
        '<script type="application/ld+json">'
        '{"license":"gone.html"}</script>',
        '<script type="application/ld+json">'
        '{"image":{"url":"pic.png",'
        '"thumbnail":{"url":"gone.png"}}}</script>',
        "<script>lottie.loadAnimation({path:'gone.json'})"
        "</script>",
        "<script>new Rive({src:'gone.riv'})</script>",
        "<script>new Howl({src:['gone.mp3']})</script>",
        "<script>PDFObject.embed('gone.pdf','#el')</script>",
        "<script>swfobject.embedSWF('gone.swf','el',1,1,'9')"
        "</script>",
        "<script>createUnityInstance(c,{dataUrl:'gone.data',"
        "frameworkUrl:'gone.js',codeUrl:'gone.wasm'})</script>",
        "<script>this.load.image('k','gone.png')</script>",
        "<script>PIXI.Assets.load('gone.png')</script>",
        "<script>new THREE.TextureLoader().load('gone.png')"
        "</script>",
        "<script>queue.loadFile('gone.png')</script>",
        "<script>queue.loadManifest([{src:'gone.png'}])</script>",
        "<script>player.src({src:'gone.mp4'})</script>",
        "<script>jwplayer('el').setup({file:'gone.mp4'})"
        "</script>",
        "<script>dash.initialize(v,'gone.mpd',true)</script>",
        "<script>shakaPlayer.load('gone.mpd')</script>",
        "<script>workbox.loadModule('gone.js')</script>",
        "<script>System.config({map:{app:'gone.js'}})</script>",
        "<script>requirejs.config({paths:{app:'gone'}})</script>",
        "<script>new PaymentRequest("
        "[{supportedMethods:'gone.html'}],{})</script>",
        "<script>navigator.credentials.get({identity:"
        "{providers:[{configURL:'gone.json'}]}})</script>",
        "<script>new FederatedCredential({id:'x',"
        "provider:'gone.html'})</script>",
        "<script>open.call(window,'gone.html')</script>",
        "<script>window.open.bind(null,'gone.html')()</script>",
        "<script>Reflect.apply(window.open,window,"
        "['gone.html'])</script>",
    ]
    for i, form in enumerate(forms):
        ui2 = _tree(tmp_path / str(i), BASE + form, GOOD_FILES)
        problems = guard.check_ui2(ui2)
        assert problems, form
    for i, extra in enumerate([
            {"developer": {"url": "gone.html"}},
            {"homepage_url": "gone.html"},
            {"related_applications": [
                {"platform": "web", "url": "gone.html"}]}]):
        ui2 = _tree(tmp_path / f"m{i}", BASE, GOOD_FILES, extra)
        assert guard.check_ui2(ui2), extra
