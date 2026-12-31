// JARVIS live updates: the single event-consumption layer.
//
// Logic adapted from Paperclip LiveUpdatesProvider + live-invalidation
// batcher/recovery (MIT, Copyright (c) 2025 Paperclip AI; upstream
// 76e93e69, ui/src/context/LiveUpdatesProvider.tsx,
// ui/src/lib/query-invalidation-batcher.ts,
// ui/src/lib/live-query-recovery.ts):
//   - one shared stream for the whole workbench; components subscribe
//     instead of opening their own socket/SSE/poll loop;
//   - subscriber dispatch iterates a snapshot and isolates handler errors
//     so one bad subscriber never breaks the shared pipeline;
//   - refresh ("invalidation") intents coalesce per subscriber with a
//     trailing throttle (fast lane) / minimum spacing (ambient lane), so
//     an event burst causes one refetch, not one per event;
//   - a refresh already in flight queues exactly one trailing refresh
//     (live-query-recovery), never an unbounded queue;
//   - reconnect uses exponential backoff 1s * 2^n capped at 15s, reset on
//     open; while disconnected a single 15s fallback poll refreshes
//     subscribers, and it stops the moment the stream reopens;
//   - reconnect / return-from-hidden resyncs every subscriber (events
//     missed while away are reconciled by refetch, not replayed into UI
//     state); the first healthy open does not double-fetch boot data;
//   - hidden tabs close the stream and drop pending invalidations.
//
// JARVIS adaptation: transport is the existing JarvisAdapter.eventStream
// (authenticated fetch SSE with cursor resume) — this module opens no
// second SSE/WebSocket and adds no polling of its own beyond the single
// disconnected fallback above. State authority stays with the adapter /
// store; subscribers only refetch real backend state. Approval events
// remain server-authorized (backend withholds them without authority);
// this layer never decides permissions.
export interface LiveEvent {
  type: string;
  seq?: number;
  id?: string;
  data?: Record<string, unknown>;
  [key: string]: unknown;
}
export interface LiveStreamHandle {
  close(): void;
  done: Promise<unknown>;
  cursor?: () => string;
}
export interface LiveAdapter {
  eventStream(opts: {
    since?: string;
    spaceId?: string;
    onOpen?: () => void;
    onEvent: (event: LiveEvent) => void;
  }): LiveStreamHandle;
}
export type LiveLane = "fast" | "ambient";
export interface LiveSubscribeOptions {
  handler?: (event: LiveEvent) => void;
  refresh?: () => unknown;
  lane?: LiveLane;
}
export interface LiveUpdatesOptions {
  batchMs?: number;
  ambientSpacingMs?: number;
  disconnectedPollMs?: number;
  getSpaceId?: () => string;
  shouldPause?: (error: unknown) => boolean;
}

interface Subscriber {
  id: number;
  prefixes: string[];
  handler?: (event: LiveEvent) => void;
  refresh?: () => unknown;
  lane: LiveLane;
  timer: ReturnType<typeof setTimeout> | null;
  lastFlushAt: number;
  inFlight: boolean;
  trailing: boolean;
}

const DEFAULT_BATCH_MS = 300;
const AMBIENT_SPACING_MS = 10_000;
const DISCONNECTED_POLL_MS = 15_000;
const RECONNECT_BASE_MS = 1_000;
const RECONNECT_CAP_MS = 15_000;

export function createLiveUpdates(
  getAdapter: () => LiveAdapter | null | undefined,
  options: LiveUpdatesOptions = {},
) {
  const batchMs = options.batchMs ?? DEFAULT_BATCH_MS;
  const ambientSpacingMs = options.ambientSpacingMs ?? AMBIENT_SPACING_MS;
  const pollMs = options.disconnectedPollMs ?? DISCONNECTED_POLL_MS;
  const subscribers = new Set<Subscriber>();
  let nextId = 1;
  let started = false;
  let closed = false;
  let connected = false;
  let everOpened = false;
  let needResync = false;
  let paused = false;
  let lastError: unknown = null;
  let reconnectAttempt = 0;
  let handle: LiveStreamHandle | null = null;
  let cursor = "";
  let lastSeq = 0;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  let pollTimer: ReturnType<typeof setInterval> | null = null;

  function scheduleRefresh(sub: Subscriber) {
    if (!sub.refresh || closed) return;
    if (sub.inFlight) {
      sub.trailing = true;
      return;
    }
    if (sub.timer !== null) return; // already coalesced into this window
    const spacing =
      sub.lane === "ambient"
        ? Math.max(batchMs, sub.lastFlushAt + ambientSpacingMs - Date.now())
        : batchMs;
    sub.timer = setTimeout(() => {
      sub.timer = null;
      flushRefresh(sub);
    }, spacing);
  }

  function flushRefresh(sub: Subscriber) {
    if (!sub.refresh || closed) return;
    if (sub.inFlight) {
      sub.trailing = true;
      return;
    }
    sub.lastFlushAt = Date.now();
    sub.inFlight = true;
    let result: unknown;
    try {
      result = sub.refresh();
    } catch {
      sub.inFlight = false;
      return;
    }
    Promise.resolve(result as PromiseLike<unknown>)
      .catch(() => undefined)
      .then(() => {
        sub.inFlight = false;
        sub.lastFlushAt = Math.max(sub.lastFlushAt, Date.now());
        if (sub.trailing && !closed) {
          sub.trailing = false;
          scheduleRefresh(sub);
        }
      });
  }

  function refreshAll() {
    for (const sub of Array.from(subscribers)) scheduleRefresh(sub);
  }

  function dispatch(event: LiveEvent) {
    if (!event || typeof event.type !== "string") return;
    const seq = typeof event.seq === "number" ? event.seq : 0;
    if (seq > 0) {
      if (seq <= lastSeq) return; // duplicate/replayed frame on this stream
      lastSeq = seq;
    }
    for (const sub of Array.from(subscribers)) {
      const matches = sub.prefixes.some(
        (p) => p === "" || p === "*" || event.type.startsWith(p),
      );
      if (!matches) continue;
      if (sub.handler) {
        try {
          sub.handler(event);
        } catch {
          // A misbehaving subscriber must never break the shared pipeline.
        }
      }
      scheduleRefresh(sub);
    }
  }

  function stopPolling() {
    if (pollTimer !== null) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }
  function startPolling() {
    if (closed || paused || pollTimer !== null) return;
    pollTimer = setInterval(refreshAll, pollMs);
  }
  function clearReconnect() {
    if (reconnectTimer !== null) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
  }
  function scheduleReconnect(error?: unknown) {
    if (closed || !started || reconnectTimer !== null) return;
    if (error !== undefined && options.shouldPause?.(error)) {
      paused = true;
      lastError = error;
      stopPolling();
      return;
    }
    reconnectAttempt += 1;
    needResync = true;
    const delay = Math.min(
      RECONNECT_CAP_MS,
      RECONNECT_BASE_MS * 2 ** Math.min(reconnectAttempt - 1, 4),
    );
    startPolling();
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null;
      connect();
    }, delay);
  }

  function connect() {
    if (closed || !started || handle) return;
    if (typeof document !== "undefined" && document.hidden) return;
    const adapter = getAdapter();
    if (!adapter || typeof adapter.eventStream !== "function") {
      scheduleReconnect();
      return;
    }
    let next: LiveStreamHandle;
    try {
      next = adapter.eventStream({
        since: cursor || undefined,
        spaceId: options.getSpaceId?.() || undefined,
        onOpen: () => {
          if (closed || (handle !== null && handle !== next)) return;
          connected = true;
          stopPolling();
          lastSeq = 0; // new stream generation; cursor resume guards replay
          const resync = needResync && everOpened;
          everOpened = true;
          needResync = false;
          reconnectAttempt = 0;
          paused = false;
          lastError = null;
          if (resync) refreshAll();
        },
        onEvent: (event) => {
          if (closed || (handle !== null && handle !== next)) return;
          dispatch(event);
        },
      });
    } catch (error) {
      scheduleReconnect(error);
      return;
    }
    handle = next;
    next.done.then(
      () => {
        if (handle !== next) return;
        handle = null;
        connected = false;
        if (next.cursor) cursor = next.cursor() || cursor;
        scheduleReconnect();
      },
      (error) => {
        if (handle !== next) return;
        handle = null;
        connected = false;
        if (next.cursor) cursor = next.cursor() || cursor;
        lastError = error ?? null;
        scheduleReconnect(error);
      },
    );
  }

  function onVisibility() {
    if (typeof document === "undefined") return;
    if (document.hidden) {
      // Hidden: close the stream, drop pending invalidations, reconcile
      // on return instead of refreshing an unseen page.
      needResync = true;
      clearReconnect();
      stopPolling();
      for (const sub of subscribers) {
        if (sub.timer !== null) clearTimeout(sub.timer);
        sub.timer = null;
        sub.trailing = false;
      }
      const active = handle;
      handle = null;
      connected = false;
      if (active) {
        if (active.cursor) cursor = active.cursor() || cursor;
        try {
          active.close();
        } catch {
          /* already closed */
        }
      }
    } else if (started && !closed && !paused) {
      connect();
    }
  }

  function subscribe(prefixes: string[], opts: LiveSubscribeOptions) {
      const sub: Subscriber = {
        id: nextId++,
        prefixes: prefixes.slice(),
        handler: opts.handler,
        refresh: opts.refresh,
        lane: opts.lane ?? "fast",
        timer: null,
        lastFlushAt: Number.NEGATIVE_INFINITY,
        inFlight: false,
        trailing: false,
      };
      subscribers.add(sub);
    return () => {
      subscribers.delete(sub);
      if (sub.timer !== null) clearTimeout(sub.timer);
      sub.timer = null;
    };
  }

  return {
    subscribe,
    subscribeRefresh(
      prefixes: string[],
      refresh: () => unknown,
      lane: LiveLane = "fast",
    ) {
      return subscribe(prefixes, { refresh, lane });
    },
    start() {
      if (started && !closed) return true;
      started = true;
      closed = false;
      paused = false;
      if (typeof document !== "undefined")
        document.addEventListener("visibilitychange", onVisibility);
      connect();
      return true;
    },
    stop() {
      closed = true;
      started = false;
      connected = false;
      clearReconnect();
      stopPolling();
      if (typeof document !== "undefined")
        document.removeEventListener("visibilitychange", onVisibility);
      const active = handle;
      handle = null;
      if (active) {
        try {
          active.close();
        } catch {
          /* already closed */
        }
      }
    },
    state() {
      return {
        started,
        connected,
        paused,
        reconnectAttempt,
        subscribers: subscribers.size,
        lastSeq,
        cursor,
        lastError:
          lastError && typeof lastError === "object" && "code" in lastError
            ? String((lastError as { code: unknown }).code)
            : lastError
              ? String(lastError)
              : null,
      };
    },
  };
}

export type LiveUpdates = ReturnType<typeof createLiveUpdates>;

declare global {
  interface Window {
    JarvisLiveUpdates?: LiveUpdates;
  }
}

// Singleton for the workbench page: created once from the bundle entry,
// fed by the page adapter. Modules subscribe; nobody else opens a stream.
export function mountLiveUpdates(
  getAdapter: () => LiveAdapter | null | undefined,
  options: LiveUpdatesOptions = {},
): LiveUpdates {
  if (window.JarvisLiveUpdates) return window.JarvisLiveUpdates;
  const live = createLiveUpdates(getAdapter, options);
  window.JarvisLiveUpdates = live;
  return live;
}
