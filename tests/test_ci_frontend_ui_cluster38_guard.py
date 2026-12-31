"""cluster38: meta og:/twitter: share media, analytics/flag/ML
endpoint props (api_host/serverUrl/transport_url/apiHost/
streamUrl/proxyUrl/endpointUrl/indexURL/modelAssetPath/jsonUrl/
atlasUrl/tileUrl/databaseURL/graphqlEndpoint/backendUrl/
brokerURL/ffmpeg coreURL/wasmURL/workerURL) and
wasmPaths/remoteHost/serverURL assignments, PaymentRequest
supportedMethods, Protected Audience seller/owner,
sharedStorage.createWorklet, Apollo/HttpLink/WebSocketLink uri,
GraphQLClient/SubscriptionClient, supabase-style createClient
(string and config-url forms), PocketBase, createDirectus,
Appwrite setEndpoint, getDatabase, Matomo setTrackerUrl,
RudderStack load, Phaser this.load.*, PIXI
Assets.load/Texture.from/Sprite.from/Loader.add, a named
*Loader receiver's load/loadAsync, paper importSVG, createjs
loadFile/loadManifest/Sound.registerSound, lottie loadAnimation
path, Live2DModel.from, Babylon Texture/CubeTexture/
VideoTexture/Sound + AssetsManager add*Task + SceneLoader
*Async spellings, three-style setDecoderPath/setTranscoderPath/
setLibraryPath/setResourcePath/setPath, map addSource geojson
data / setGlyphs / setSprite, ArcGIS *Layer url, Cesium
imagery/terrain provider url, OpenLayers TileJSON/OGC/IIIF/
Zoomify/GeoTIFF/VectorTile/UTFGrid url props, dash.js
attachSource, wavesurfer load / WaveSurfer.create url,
SC.Widget load, jwplayer playlist file, Tone.Sampler urls,
pyodide loadPackage, micropip.install,
tf.io.browserHTTPRequest / tf.data.csv, MediaPipe
FilesetResolver.for*Tasks, Teachable Machine tm*.load, ml5.*,
KerasJS filepath, model-viewer environment-image/skybox-image,
plain data-url/data-href, Turbo.visit, htmx.ajax,
InAppBrowser.open, shell.openExternal, showModalDialog,
request.get/post/... by name, unfetch, fetchEventSource,
fetchFile, eio.Socket, createCable, Centrifuge,
EventSourcePolyfill, Ollama/MeiliSearch host, QdrantClient url,
ChromaClient path, Emscripten/sql.js locateFile CDN prefix,
browserconfig tile-logo src, applet param
source/image/url/filename/qtsrc/target/mrl values, .object
assignment, a *Loader load([...]) URL array, manifest widgets
template/data and an archive="a.jar,https://..." list.

fix20-35 and cluster23-37 counted native/custom-tag attributes,
assignment, setAttribute, bracket, constructor, network-API,
indirect assignment and loader/client-by-name forms -- but every
form above measured 0 against the 0 external budget. Local
forms and <a href> navigation stay uncounted; bare $.ajax/$.get
and bare loader.load stay uncounted (generic verbs); head
profile, blockquote cite and img longdesc are not fetched.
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


def test_meta_and_endpoint_prop_forms_count():
    mod = _module()
    for text in (
            f'<meta property="og:image" content="{U}.png">',
            f'<meta property="og:image:secure_url" content="{U}.png">',
            f'<meta property="og:video" content="{U}.mp4">',
            f'<meta name="twitter:image" content="{U}.png">',
            f'<meta name="twitter:player:stream" content="{U}.m3u8">',
            f'posthog.init(k,{{api_host:"{U}"}})',
            f'amplitude.init(k,{{serverUrl:"{U}"}})',
            f"gtag('config',id,{{transport_url:'{U}'}})",
            f'new GrowthBook({{apiHost:"{U}"}})',
            f'LDClient.initialize(k,u,{{streamUrl:"{U}"}})',
            f'loadPyodide({{indexURL:"{U}/pyodide/"}})',
            f'FaceLandmarker.createFromOptions(fs,'
            f'{{baseOptions:{{modelAssetPath:"{U}.task"}}}})',
            f'new spine.SpinePlayer(el,{{jsonUrl:"{U}.json"}})',
            f'new atlas.layer.TileLayer({{tileUrl:"{U}/t.png"}})',
            f'initializeApp({{databaseURL:"{U}"}})',
            f'fal.config({{proxyUrl:"{U}/proxy"}})',
            f'ffmpeg.load({{coreURL:"{U}/core.js"}})',
            f'ort.env.wasm.wasmPaths="{U}/ort/"',
            f'env.remoteHost="{U}/"',
            f'Parse.serverURL="{U}/parse"',
            f'new PaymentRequest([{{supportedMethods:"{U}/pay"}}],d)',
            f'navigator.runAdAuction({{seller:"{U}"}})',
            f'navigator.joinAdInterestGroup({{owner:"{U}",name:"g"}})',
            f'sharedStorage.createWorklet("{U}.js")',
            'connect({servers:["wss://cdn.example/nats"]})',
            'new Client({brokerURL:"wss://cdn.example/mqtt"})'):
        assert mod._external_load_count(text) == 1, text


def test_client_by_name_forms_count():
    mod = _module()
    for text in (
            f'new ApolloClient({{uri:"{U}/graphql",cache}})',
            f'createHttpLink({{uri:"{U}/graphql"}})',
            'new WebSocketLink({uri:"wss://cdn.example/sub"})',
            f'new GraphQLClient("{U}/graphql")',
            'new SubscriptionClient("wss://cdn.example/sub",{})',
            f'createClient("{U}",key)',
            f'createClient({{url:"{U}/graphql"}})',
            f'new PocketBase("{U}")',
            f'createDirectus("{U}")',
            'createCable("wss://cdn.example/cable")',
            f'client.setEndpoint("{U}/v1")',
            f'getDatabase(app,"{U}")',
            f"_paq.push(['setTrackerUrl','{U}/matomo.php'])",
            f'rudderanalytics.load(k,"{U}")',
            f'request.get("{U}/api")',
            f'unfetch("{U}/api")',
            f'fetchEventSource("{U}/events")',
            f'fetchFile("{U}/data.bin")',
            'new Centrifuge("wss://cdn.example/conn")',
            f'new EventSourcePolyfill("{U}/events")',
            'new eio.Socket("wss://cdn.example/eio")',
            f'new ConvexReactClient("{U}")',
            f'new Ollama({{host:"{U}"}})',
            f'new MeiliSearch({{host:"{U}"}})',
            f'new QdrantClient({{url:"{U}"}})',
            f'new ChromaClient({{path:"{U}"}})',
            f'initSqlJs({{locateFile:file=>"{U}/"+file}})',
            f'Turbo.visit("{U}/page")',
            f'htmx.ajax("GET","{U}/frag",{{target:"#x"}})',
            f'cordova.InAppBrowser.open("{U}/page","_blank")',
            f'shell.openExternal("{U}/page")',
            f'window.showModalDialog("{U}/dialog.html")'):
        assert mod._external_load_count(text) == 1, text


def test_loader_and_media_by_name_count():
    mod = _module()
    for text in (
            f'this.load.image("k","{U}.png")',
            f'this.load.audio("k","{U}.mp3")',
            f'this.load.setBaseURL("{U}/")',
            f'PIXI.Assets.load("{U}.png")',
            f'PIXI.Texture.from("{U}.png")',
            f'PIXI.Sprite.from("{U}.png")',
            f'new PIXI.Loader().add("k","{U}.png")',
            f'textureLoader.load("{U}.png")',
            f'project.importSVG("{U}.svg")',
            f'new createjs.LoadQueue().loadFile("{U}.png")',
            f'queue.loadManifest("{U}/manifest.json")',
            f'createjs.Sound.registerSound("{U}.mp3","id")',
            f'lottie.loadAnimation({{path:"{U}.json",container}})',
            f'Live2DModel.from("{U}.model3.json")',
            f'new BABYLON.Texture("{U}.png",scene)',
            f'new BABYLON.VideoTexture("v","{U}.mp4",scene)',
            f'new BABYLON.Sound("s","{U}.mp3",scene)',
            f'assetsManager.addMeshTask("t","","{U}/","m.glb")',
            f'BABYLON.SceneLoader.ImportMeshAsync("","{U}/","m.glb")',
            f'dracoLoader.setDecoderPath("{U}/draco/")',
            f'loader.setPath("{U}/")',
            f'map.addSource("s",{{type:"geojson",data:"{U}.geojson"}})',
            f'map.setGlyphs("{U}/fonts/{{fontstack}}/{{range}}.pbf")',
            f'map.setSprite("{U}/sprite")',
            f'new FeatureLayer({{url:"{U}/arcgis/rest/services/X"}})',
            f'new Cesium.WebMapServiceImageryProvider('
            f'{{url:"{U}/wms",layers:"x"}})',
            f'new Cesium.CesiumTerrainProvider({{url:"{U}/terrain"}})',
            f'new TileJSON({{url:"{U}/tiles.json"}})',
            f'new IIIF({{url:"{U}/iiif/info.json"}})',
            f'player.attachSource("{U}/manifest.mpd")',
            f'wavesurfer.load("{U}.mp3")',
            f'WaveSurfer.create({{container,url:"{U}.mp3"}})',
            f'SC.Widget(iframe).load("{U}/track")',
            f'jwplayer("p").setup({{playlist:[{{file:"{U}.mp4"}}]}})',
            f'new Tone.Sampler({{urls:{{C4:"{U}/c4.mp3"}}}})',
            f'pyodide.loadPackage("{U}/pkg.whl")',
            f'micropip.install("{U}/pkg.whl")',
            f'tf.io.browserHTTPRequest("{U}/model.json")',
            f'tf.data.csv("{U}/data.csv")',
            f'FilesetResolver.forVisionTasks("{U}/wasm")',
            f'tmImage.load("{U}/model.json","{U}/metadata.json")',
            f'ml5.imageClassifier("{U}/model.json")',
            f'new KerasJS.Model({{filepath:"{U}/model.bin"}})'):
        assert mod._external_load_count(text) == 1, text
    assert mod._external_load_count(
        f'new THREE.CubeTextureLoader().load('
        f'["{U}/px.png","{U}/nx.png"])') == 2


def test_attr_param_manifest_archive_forms_count():
    mod = _module()
    for text in (
            f'<model-viewer environment-image="{U}.hdr">'
            f'</model-viewer>',
            f'<model-viewer skybox-image="{U}.hdr"></model-viewer>',
            f'<div data-url="{U}/embed"></div>',
            f'<my-el data-url="{U}"></my-el>',
            f'<div data-href="{U}/x"></div>',
            f'<amp-facebook data-href="{U}/post"></amp-facebook>',
            f'<object><param name="source" value="{U}/app.xap">'
            f'</object>',
            f'<applet code="A.class">'
            f'<param name="image" value="{U}.gif"></applet>',
            f'<object><param name="URL" value="{U}.wmv"></object>',
            f'<tile><square150x150logo src="{U}.png"/></tile>',
            f'applet.object="{U}/x.ser"'):
        assert mod._external_load_count(text) == 1, text
    assert mod._external_load_count(
        f'{{"widgets":[{{"template":"{U}/w.json",'
        f'"data":"{U}/d.json"}}]}}') == 2
    assert mod._external_load_count(
        f'<applet archive="a.jar,{U}/b.jar" code="A.class">'
        f'</applet>') == 1
    assert mod._external_load_count(
        f'<applet archive="{U}/a.jar,{U}/b.jar" code="A.class">'
        f'</applet>') == 2


def test_local_and_navigation_forms_stay_uncounted():
    mod = _module()
    for text in (
            '<meta property="og:image" content="/local.png">',
            '<meta name="twitter:image" content="/local.png">',
            '<a href="https://example.com/page">x</a>',
            '<head profile="https://example.com/profile">',
            '<blockquote cite="https://example.com/q">x</blockquote>',
            '<img src="/x.png" longdesc="https://example.com/d">',
            'const x={url:"https://example.com/download"}',
            "posthog.init(k,{api_host:'/api'})",
            "createClient('/api',key)",
            "this.load.image('k','/local.png')",
            "PIXI.Assets.load('/local.png')",
            "textureLoader.load('/local.png')",
            "loader.load('https://cdn.example/x.png')",
            "$.ajax({url:'https://cdn.example/api'})",
            "$.get('https://cdn.example/api')",
            '<div data-url="/embed" data-href="/x"></div>',
            '<model-viewer environment-image="/env.hdr">'
            '</model-viewer>',
            "lottie.loadAnimation({path:'/anim.json'})",
            "map.setSprite('/sprite')",
            "request.get('/api')",
            "Turbo.visit('/page')"):
        assert mod._external_load_count(text) == 0, text
