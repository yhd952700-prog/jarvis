/* JARVIS workbench service worker — Workbox (Google, MIT) is the sole
 * caching/routing authority. Built by vite.sw.config.ts into
 * ui2-workbench/sw.js (served same-origin at /ui2/sw.js, scope /ui2/).
 * Never hand-edit the built file; edit this source and run
 * `npm run build:sw` in frontend/.
 *
 * Policy (unchanged from the retired hand-written worker):
 * - Only the app shell is precached (HTML/manifest/icons) so the
 *   workbench is installable and opens offline.
 * - /v1 API (and API docs) is NetworkOnly for every method: business
 *   data is never cached. Desktop/phone share one backend; freshness
 *   comes from the server, not a local cache copy.
 * - Navigations under /ui2/ fall back to the precached shell.
 * - Other same-origin /ui2/ assets: stale-while-revalidate, bounded.
 * - Precache revisions are content hashes injected at build time;
 *   cleanupOutdatedCaches drops superseded shell versions. */

import { clientsClaim } from "workbox-core";
import { ExpirationPlugin } from "workbox-expiration";
import {
  cleanupOutdatedCaches,
  createHandlerBoundToURL,
  precacheAndRoute,
} from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { NetworkOnly, StaleWhileRevalidate } from "workbox-strategies";
import { registerPushHandlers } from "./sw-push";

declare const self: ServiceWorkerGlobalScope;
/* Injected by vite.sw.config.ts: [{url, revision}] content hashes. */
declare const __PRECACHE_MANIFEST__: Array<{ url: string; revision: string }>;

self.skipWaiting();
clientsClaim();

precacheAndRoute(__PRECACHE_MANIFEST__);
cleanupOutdatedCaches();

/* API: network only, never cached, every method. Registered before
 * the asset route so nothing under /v1 can fall into a cache. */
const isApi = ({ url }: { url: URL }): boolean =>
  url.origin === self.location.origin &&
  (url.pathname.startsWith("/v1/") ||
    url.pathname === "/openapi.json" ||
    url.pathname.startsWith("/docs") ||
    url.pathname.startsWith("/redoc"));
for (const method of ["GET", "POST", "PUT", "PATCH", "DELETE"] as const) {
  registerRoute(isApi, new NetworkOnly(), method);
}

/* Navigation fallback to the precached shell (offline open). */
registerRoute(
  new NavigationRoute(createHandlerBoundToURL("/ui2/index.html"), {
    allowlist: [/^\/ui2\//],
  }),
);

/* Remaining same-origin shell assets (rig art, extra icons). */
registerRoute(
  ({ url, request }) =>
    url.origin === self.location.origin &&
    url.pathname.startsWith("/ui2/") &&
    request.method === "GET",
  new StaleWhileRevalidate({
    cacheName: "jarvis-ui2-assets-v1",
    plugins: [
      new ExpirationPlugin({
        maxEntries: 128,
        maxAgeSeconds: 30 * 24 * 60 * 60,
        purgeOnQuotaError: true,
      }),
    ],
  }),
);

registerPushHandlers();
