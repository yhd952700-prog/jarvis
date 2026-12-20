/* Web Push handlers for the ui2 shell worker (watch tier-1).
 * Ported verbatim in behaviour from the retired hand-written
 * ui2-workbench/sw.js; the subscription itself still lives on the
 * dedicated /push/ registration (backend PUSH_SW_JS) — these handlers
 * keep the shell worker able to show/deep-link a push if a
 * subscription is ever bound to it, and notify pages on rotation.
 * No token in the worker: approval decisions happen in the page
 * against the same approval ledger, never here. */

declare const self: ServiceWorkerGlobalScope;

function pushTargetUrl(raw: string | undefined): string {
  const fallback = self.location.origin + "/ui2/?live=1";
  try {
    const u = new URL(raw || "/ui2/?live=1", self.location.origin);
    /* Cross-origin targets always fall back to the workbench home:
     * a push payload must never become an open redirect. */
    if (u.origin !== self.location.origin) return fallback;
    const approval = u.searchParams.get("approval");
    if (approval) {
      return (
        self.location.origin +
        "/ui2/?live=1&approval=" +
        encodeURIComponent(approval)
      );
    }
    if (u.pathname.indexOf("/ui2/") === 0) {
      u.searchParams.set("live", "1");
      return u.href;
    }
    return fallback;
  } catch {
    return fallback;
  }
}

export function registerPushHandlers(): void {
  self.addEventListener("push", (event) => {
    let data: { title?: string; body?: string; url?: string; tag?: string } =
      {};
    try {
      if (event.data) data = event.data.json();
    } catch {
      try {
        data = { body: event.data ? event.data.text() : "" };
      } catch {
        /* empty payload: fall through to defaults */
      }
    }
    const title = data.title || "JARVIS 提醒";
    event.waitUntil(
      self.registration.showNotification(title, {
        body: data.body || "",
        icon: "/ui2/icons/icon-192.png",
        badge: "/ui2/icons/icon-192.png",
        tag: data.tag || "jarvis-push",
        data: { url: pushTargetUrl(data.url) },
      }),
    );
  });

  self.addEventListener("notificationclick", (event) => {
    event.notification.close();
    const target = pushTargetUrl(
      (event.notification.data as { url?: string } | undefined)?.url,
    );
    event.waitUntil(
      self.clients
        .matchAll({ type: "window", includeUncontrolled: true })
        .then((list) => {
          for (const client of list) {
            let path = "";
            try {
              path = new URL(client.url).pathname;
            } catch {
              /* unparsable client URL: skip */
            }
            if (path.indexOf("/ui2/") === 0 && "focus" in client) {
              const windowClient = client as WindowClient;
              return windowClient
                .focus()
                .then((focused) => {
                  const c: WindowClient = focused || windowClient;
                  return c.navigate(target).catch(() => {
                    c.postMessage({
                      type: "jarvis-push-navigate",
                      url: target,
                    });
                  });
                })
                .catch(() => self.clients.openWindow(target));
            }
          }
          return self.clients.openWindow(target);
        }),
    );
  });

  /* Browser rotates the subscription: re-subscribe with the old
   * options and tell pages to re-register the new endpoint with the
   * backend (the worker has no token and never calls it directly;
   * with no page open, settings re-registers on next visit). */
  self.addEventListener("pushsubscriptionchange", (event) => {
    const opts =
      (event as ExtendableEvent & {
        oldSubscription?: PushSubscription | null;
      }).oldSubscription?.options;
    if (!opts) return;
    event.waitUntil(
      self.registration.pushManager
        .subscribe(opts)
        .then(() =>
          self.clients.matchAll({
            type: "window",
            includeUncontrolled: true,
          }),
        )
        .then((list) => {
          list.forEach((client) => {
            client.postMessage({ type: "jarvis-push-resubscribed" });
          });
        })
        .catch(() => {
          /* re-subscribe failed: settings shows unsubscribed honestly */
        }),
    );
  });
}
