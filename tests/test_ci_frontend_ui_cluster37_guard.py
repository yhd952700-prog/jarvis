"""cluster37: hyphenated custom-element load attributes
(model-viewer/lottie-player/amp-*/turbo-frame/spline-viewer
src/poster/icon/url/config/model/file/source/endpoint), AMP
action-xhr, HTMX hx-get/post/put/patch/delete + hx-ws/hx-sse
connect, JSX-brace / Vue-Alpine :src / Angular [attr.src] /
Lit .src=${} literal bindings, jQuery .attr/.prop setters,
SVG href.baseVal assignment, FontFace local()+url() source,
parenthesised qualified constructors, *Loader().loadAsync,
map setStyle/addSource tiles/loadImage, Leaflet
iconUrl/imageOverlay/videoOverlay, OpenLayers source url
props, Cesium DataSource.load/UrlTemplateImageryProvider/
Model.fromGltf, tf.loadLayersModel/loadGraphModel,
ort.InferenceSession.create, faceapi loadFromUri, Howl src
array, Unity dataUrl/frameworkUrl/codeUrl/streamingAssetsUrl
+ UnityLoader.instantiate, swfobject.embedSWF,
PDFObject.embed, shaka Player load, Babylon Tools.LoadFile,
registerProtocolHandler, ky/got prefixUrl, axios
defaults.baseURL assignment, Ext.Ajax.request/dojo.xhrGet/
Ajax.Request/Updater, lazy data-bg/data-bgset/data-original/
data-zoom-image, Stimulus data-*-url-value, data-endpoint/
data-*-url config attributes, manifest default_path/
new_note_url, markdown image.

fix20-29 and cluster23-36 counted native-tag attributes,
assignment, setAttribute, bracket, constructor, network-API,
indirect assignment, Reflect and loader/client-by-name forms
-- but every form above measured 0 against the 0 external
budget. Local forms and <a href> navigation stay uncounted;
bare $.ajax/$.get stay uncounted (generic verbs);
loadFromUrl already counted via the CSS url() spelling.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
U = "https://cdn.example/x"


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_custom_element_and_amp_htmx_forms_count():
    mod = _module()
    for text in (
            f'<model-viewer src="{U}.glb"></model-viewer>',
            f'<lottie-player src="{U}.json"></lottie-player>',
            f'<amp-img src="{U}.jpg"></amp-img>',
            f'<amp-list src="{U}.json"></amp-list>',
            f'<amp-analytics config="{U}.json"></amp-analytics>',
            f'<spline-viewer url="{U}"></spline-viewer>',
            f'<my-icon icon="{U}.svg"></my-icon>',
            f'<babylon-viewer model="{U}.glb"></babylon-viewer>',
            f'<turbo-frame src="{U}"></turbo-frame>',
            f'<form action-xhr="{U}" method="post"></form>',
            f'<div hx-get="{U}"></div>',
            f'<form hx-post="{U}"></form>',
            f'<div data-hx-delete="{U}"></div>',
            '<div hx-ws="connect:wss://cdn.example/ws"></div>',
            f'<div hx-sse="connect:{U}"></div>'):
        assert mod._external_load_count(text) == 1, text


def test_binding_and_setter_forms_count():
    mod = _module()
    for text in (
            f"<img src={{`{U}.jpg`}} />",
            f"<img :src=\"'{U}.jpg'\" />",
            f"<img [attr.src]=\"'{U}.jpg'\" />",
            f"<my-el .src=${{`{U}.jpg`}}></my-el>",
            f"$('img').attr('src','{U}.jpg')",
            f"$('link').prop('href','{U}.css')",
            f"use.href.baseVal='{U}.svg#i'",
            f"new FontFace('F',\"local(Arial), url({U}.woff2)\")",
            f"new (window.Worker)('{U}.js')",
            "new (self.WebSocket)('wss://cdn.example/ws')"):
        assert mod._external_load_count(text) == 1, text


def test_loader_and_client_by_name_count():
    mod = _module()
    for text in (
            f"new GLTFLoader().loadAsync('{U}.glb')",
            f"map.setStyle('{U}.json')",
            f"map.addSource('s',{{tiles:['{U}/{{z}}/{{x}}/{{y}}.png']}})",
            f"map.loadImage('{U}.png',cb)",
            f"L.icon({{iconUrl:'{U}.png'}})",
            f"L.imageOverlay('{U}.jpg',b)",
            f"L.videoOverlay('{U}.mp4',b)",
            f"new XYZ({{url:'{U}/{{z}}/{{x}}/{{y}}.png'}})",
            f"new VectorSource({{url:'{U}.geojson'}})",
            f"Cesium.GeoJsonDataSource.load('{U}.geojson')",
            f"new Cesium.UrlTemplateImageryProvider({{url:'{U}.png'}})",
            f"Cesium.Model.fromGltf({{url:'{U}.glb'}})",
            f"tf.loadLayersModel('{U}/model.json')",
            f"tf.loadGraphModel('{U}/model.json')",
            f"ort.InferenceSession.create('{U}.onnx')",
            f"faceapi.nets.ssdMobilenetv1.loadFromUri('{U}/models')",
            f"createUnityInstance(c,{{dataUrl:'{U}.data'}})",
            f"createUnityInstance(c,{{codeUrl:'{U}.wasm'}})",
            f"UnityLoader.instantiate('c','{U}.json')",
            f"swfobject.embedSWF('{U}.swf','id',1,1,'9')",
            f"PDFObject.embed('{U}.pdf','#x')",
            f"new shaka.Player(v).load('{U}.mpd')",
            f"BABYLON.Tools.LoadFile('{U}.json',cb)",
            f"navigator.registerProtocolHandler('web+x','{U}/?u=%s')",
            f"ky.create({{prefixUrl:'{U}'}})",
            f"got.extend({{prefixUrl:'{U}'}})",
            f"axios.defaults.baseURL='{U}'",
            f"Ext.Ajax.request({{url:'{U}'}})",
            f"dojo.xhrGet({{url:'{U}'}})",
            f"new Ajax.Request('{U}')",
            f"new Ajax.Updater('id','{U}')"):
        assert mod._external_load_count(text) == 1, text
    assert mod._external_load_count(
        f"new Howl({{src:['{U}.mp3','{U}.ogg']}})") == 2


def test_lazy_config_manifest_markdown_forms_count():
    mod = _module()
    for text in (
            f'<div data-bg="{U}.jpg"></div>',
            f'<div data-bgset="{U}.jpg 1x"></div>',
            f'<div data-original="{U}.jpg"></div>',
            f'<div data-zoom-image="{U}.jpg"></div>',
            f'<div data-search-url-value="{U}"></div>',
            f'<div data-endpoint="{U}"></div>',
            f'<div data-api-url="{U}"></div>',
            f'{{"default_path":"{U}"}}',
            f'{{"new_note_url":"{U}"}}',
            f"![alt]({U}.jpg)"):
        assert mod._external_load_count(text) == 1, text


def test_local_and_navigation_forms_stay_uncounted():
    mod = _module()
    for text in (
            '<model-viewer src="/local.glb" poster="/p.png">'
            '</model-viewer>',
            '<div hx-get="/api/x"></div>',
            '<a href="https://example.com/page">x</a>',
            "<img src={`/local.jpg`} :src=\"'/local.jpg'\" />",
            "$('img').attr('src','/local.jpg')",
            "use.href.baseVal='#icon'",
            "new FontFace('F',\"local(Arial)\")",
            "new (window.Worker)('/w.js')",
            "map.setStyle('/style.json')",
            "L.icon({iconUrl:'/i.png'})",
            '<div data-bg="/bg.jpg" data-endpoint="/api"></div>',
            "![alt](/local.jpg) [text](https://example.com)",
            "<my-el .src=${`/local.jpg`}></my-el>",
            "ky.create({prefixUrl:'/api'})",
            "axios.defaults.baseURL='/api'",
            '<amp-img src="/local.jpg"></amp-img>',
            '<form action-xhr="/submit"></form>'):
        assert mod._external_load_count(text) == 0, text
