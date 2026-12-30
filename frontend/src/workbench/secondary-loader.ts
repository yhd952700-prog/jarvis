import { lazyImport } from "./lazy-chunk";
// First-screen shell proxies for the secondary islands chunk
// (settings/profile/org/skills/apps/connect/usage/calendar/files/
// task). Host contract is unchanged: JarvisIslandsBoot exposes the
// same mount names and the host keeps calling them synchronously
// with fresh snapshots. Before the chunk lands, only the latest
// call per surface AND target container is kept (desktop and phone
// containers render the same surface side by side; keying by surface
// alone would drop the desktop mount) and replayed once on load;
// load failure resets the cache
// (next call retries) and labels the target honestly instead of
// leaving a dead blank surface.
type AnyFn = (...args: any[]) => any;
type SecondaryModule = Record<string, AnyFn>;

let modulePromise: Promise<SecondaryModule> | null = null;
let loaded: SecondaryModule | null = null;
const pending = new Map<string, [string, any[]]>();

function loadSecondary(): Promise<SecondaryModule> {
  if (!modulePromise) {
    modulePromise = lazyImport<SecondaryModule>("secondary-islands.js")
      .then((mod) => {
        loaded = mod;
        const queued = [...pending.values()];
        pending.clear();
        for (const [name, args] of queued) {
          try { mod[name](...args); } catch (_) { /* surface owns errors */ }
        }
        return mod;
      });
    modulePromise.catch(() => { modulePromise = null; });
  }
  return modulePromise;
}

function labelFailure(args: any[]): void {
  const first = args[0];
  const el = first instanceof HTMLElement
    ? first
    : typeof first === "string"
      ? document.getElementById(first)
      : null;
  if (el && !el.hasChildNodes()) {
    el.setAttribute("data-secondary-load", "failed");
    el.textContent = "组件加载失败，请重新打开此页重试。";
  }
}

function proxyMount(name: string): AnyFn {
  return (...args: any[]) => {
    if (loaded) return loaded[name](...args);
    const target = args[0] instanceof HTMLElement
      ? args[0].id : String(args[0] ?? "");
    pending.set(name + "@" + target, [name, args]);
    loadSecondary().catch(() => labelFailure(args));
    return undefined;
  };
}

export const mountSettingsIsland = proxyMount("mountSettingsIsland");
export const mountSkillsIsland = proxyMount("mountSkillsIsland");
export const mountSkillsModal = proxyMount("mountSkillsModal");
export const mountAppsIsland = proxyMount("mountAppsIsland");
export const mountAppsError = proxyMount("mountAppsError");
export const mountAppsModal = proxyMount("mountAppsModal");
export const mountConnectIsland = proxyMount("mountConnectIsland");
export const mountUsageIsland = proxyMount("mountUsageIsland");
export const mountApprovalTierIsland = proxyMount("mountApprovalTierIsland");
export const mountMemoryIsland = proxyMount("mountMemoryIsland");
export const mountChannelsIsland = proxyMount("mountChannelsIsland");
export const mountSkillRunIsland = proxyMount("mountSkillRunIsland");
export const mountToolsRunIsland = proxyMount("mountToolsRunIsland");
// Calendar (FullCalendar) ships as its own chunk so opening
// settings/org/etc. never pays for it; latest render per target
// container wins (desktop work page + phone container both mount).
let calendarModule: Promise<SecondaryModule> | null = null;
let calendarLoaded: SecondaryModule | null = null;
const calendarPending = new Map<string, any[]>();
export function renderCalendarIsland(...args: any[]): void {
  if (calendarLoaded) { calendarLoaded.renderCalendarIsland(...args); return; }
  calendarPending.set(String(args[0] ?? ""), args);
  if (!calendarModule) {
    calendarModule = lazyImport<SecondaryModule>("calendar-island.js").then((mod) => {
        calendarLoaded = mod;
        const queued = [...calendarPending.values()];
        calendarPending.clear();
        for (const args of queued) {
          try { mod.renderCalendarIsland(...args); }
          catch (_) { /* surface owns errors */ }
        }
        return mod;
      });
    calendarModule.catch(() => {
      calendarModule = null;
      labelFailure(args);
    });
  }
}
export const renderFilesIsland = proxyMount("renderFilesIsland");
export const renderTaskIsland = proxyMount("renderTaskIsland");
export const renderEvidenceIsland = proxyMount("renderEvidenceIsland");

// Profile returns an unmount function the host keeps; proxy it so an
// unmount before the chunk lands cancels the pending mount.
export function mountProfileIsland(...args: any[]): () => void {
  let cancelled = false;
  let realUnmount: (() => void) | null = null;
  if (loaded) {
    realUnmount = loaded.mountProfileIsland(...args);
  } else {
    loadSecondary()
      .then((mod) => {
        if (!cancelled) realUnmount = mod.mountProfileIsland(...args);
      })
      .catch(() => labelFailure(args));
  }
  return () => {
    cancelled = true;
    if (realUnmount) realUnmount();
  };
}

// Command palette dialog returns an unmount function the host
// keeps (gsUnmount); proxy it so an unmount before the chunk
// lands cancels the pending mount. The entry button stays in
// the first-screen shell (menus-island), downshift does not.
export function mountGlobalSearch(...args: any[]): () => void {
  let cancelled = false;
  let realUnmount: (() => void) | null = null;
  if (loaded) {
    realUnmount = loaded.mountGlobalSearch(...args);
  } else {
    loadSecondary()
      .then((mod) => {
        if (!cancelled) realUnmount = mod.mountGlobalSearch(...args);
      })
      .catch(() => labelFailure(args));
  }
  return () => {
    cancelled = true;
    if (realUnmount) realUnmount();
  };
}

// Org stage returns a handle whose render methods the host calls
// with fresh snapshots; queue the latest call per method until the
// real handle exists, then replay.
export function mountOrgStageIsland(bridge: any): Record<string, AnyFn> {
  let real: Record<string, AnyFn> | null = null;
  const queued = new Map<string, any[]>();
  if (loaded) {
    real = loaded.mountOrgStageIsland(bridge);
  } else {
    loadSecondary()
      .then((mod) => {
        const handle = mod.mountOrgStageIsland(bridge);
        real = handle;
        for (const [method, args] of queued) {
          try { handle[method](...args); } catch (_) { /* surface owns errors */ }
        }
        queued.clear();
      })
      .catch(() => { /* nav/org targets labelled on next render call */ });
  }
  return new Proxy({}, {
    get: (_target, prop) => {
      if (typeof prop !== "string") return undefined;
      return (...args: any[]) => {
        if (real) return real[prop](...args);
        queued.set(prop, args);
        return undefined;
      };
    },
  }) as Record<string, AnyFn>;
}
