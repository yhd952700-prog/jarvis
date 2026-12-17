/* JARVIS 工作台 Service Worker（/ui2 同源）。
 * 只缓存应用外壳（HTML/JS/manifest/图标），让手机可安装、可离线打开外壳；
 * /v1 等 API 一律 network-only，永不缓存业务数据——桌面/手机同数据靠
 * 同一后端 + /v1/cross-device/version 版本探针，不靠本地缓存副本。
 * 外壳用 stale-while-revalidate：先回缓存秒开，后台拉新版下次生效，
 * 避免旧外壳长期钉住（index.html 本身服务端 no-cache）。 */
var CACHE = "jarvis-ui2-shell-v2";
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

/* 系统推送（Web Push，手表第 1 档前置①）：后端负载 {title,body,url,tag}
 * （approval_push 深链 url=/?approval=<id>）。只显示通知 + 点击深链回
 * ui2 对应页，不在 SW 里批/驳（无令牌，处置回同一审批账在页面完成）。 */
function pushTargetUrl(raw) {
  var fallback = self.location.origin + "/ui2/?live=1";
  try {
    var u = new URL(raw || "/ui2/?live=1", self.location.origin);
    /* 跨源目标一律回工作台首页，推送负载不做开放重定向。 */
    if (u.origin !== self.location.origin) return fallback;
    var approval = u.searchParams.get("approval");
    if (approval) {
      return self.location.origin + "/ui2/?live=1&approval=" +
        encodeURIComponent(approval);
    }
    if (u.pathname.indexOf("/ui2/") === 0) {
      u.searchParams.set("live", "1");
      return u.href;
    }
    return fallback;
  } catch (e) { return fallback; }
}

self.addEventListener("push", function (event) {
  var data = {};
  try { if (event.data) data = event.data.json(); } catch (e) {
    try { data = { body: event.data ? event.data.text() : "" }; } catch (e2) {}
  }
  var title = (data && data.title) || "JARVIS 提醒";
  event.waitUntil(self.registration.showNotification(title, {
    body: (data && data.body) || "",
    icon: "/ui2/icons/icon-192.png",
    badge: "/ui2/icons/icon-192.png",
    tag: (data && data.tag) || "jarvis-push",
    data: { url: pushTargetUrl(data && data.url) }
  }));
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var target = pushTargetUrl(
    event.notification.data && event.notification.data.url);
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true })
      .then(function (list) {
        for (var i = 0; i < list.length; i++) {
          var client = list[i];
          var path = "";
          try { path = new URL(client.url).pathname; } catch (e) {}
          if (path.indexOf("/ui2/") === 0 && "focus" in client) {
            return client.focus().then(function (focused) {
              var c = focused || client;
              if (c && "navigate" in c) {
                return c.navigate(target).catch(function () {
                  c.postMessage({ type: "jarvis-push-navigate", url: target });
                });
              }
              if (c) c.postMessage({ type: "jarvis-push-navigate", url: target });
              return null;
            }).catch(function () { return clients.openWindow(target); });
          }
        }
        return clients.openWindow(target);
      })
  );
});

/* 浏览器轮换订阅时按旧选项重订，并通知页面向后端重新登记新 endpoint
 * （SW 无令牌不直调后端；无页面时下次打开设置会自动重新登记）。 */
self.addEventListener("pushsubscriptionchange", function (event) {
  var opts = event.oldSubscription && event.oldSubscription.options;
  if (!opts) return;
  event.waitUntil(
    self.registration.pushManager.subscribe(opts).then(function () {
      return clients.matchAll({ type: "window", includeUncontrolled: true });
    }).then(function (list) {
      list.forEach(function (client) {
        client.postMessage({ type: "jarvis-push-resubscribed" });
      });
    }).catch(function () { /* 重订失败：设置页状态会如实显示未订阅 */ })
  );
});
