/* JARVIS 工作台 Service Worker（/ui2 同源）。
 * 只缓存应用外壳（HTML/JS/manifest/图标），让手机可安装、可离线打开外壳；
 * /v1 等 API 一律 network-only，永不缓存业务数据——桌面/手机同数据靠
 * 同一后端 + /v1/cross-device/version 版本探针，不靠本地缓存副本。
 * 外壳用 stale-while-revalidate：先回缓存秒开，后台拉新版下次生效，
 * 避免旧外壳长期钉住（index.html 本身服务端 no-cache）。 */
var CACHE = "jarvis-ui2-shell-v1";
var SHELL = [
  "/ui2/",
  "/ui2/index.html",
  "/ui2/adapter.js",
  "/ui2/manifest.webmanifest",
  "/ui2/icons/icon-192.png",
  "/ui2/icons/icon-512.png"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) { return cache.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        return key === CACHE ? null : caches.delete(key);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  var url = new URL(event.request.url);
  if (event.request.method !== "GET") return;
  /* API 与跨源：直达网络，不进缓存。 */
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/ui2/") !== 0) return;

  if (event.request.mode === "navigate") {
    /* 导航 network-first：在线拿最新外壳，离线回缓存外壳。 */
    event.respondWith(
      fetch(event.request).catch(function () {
        return caches.match("/ui2/index.html");
      })
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then(function (cached) {
      var network = fetch(event.request).then(function (resp) {
        if (resp && resp.ok) {
          var copy = resp.clone();
          caches.open(CACHE).then(function (cache) { cache.put(event.request, copy); });
        }
        return resp;
      }).catch(function () { return cached; });
      return cached || network;
    })
  );
});
