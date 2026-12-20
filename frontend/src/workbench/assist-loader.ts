// Shared loader for the assist lazy chunk (pairing QR + fuzzy
// mention ranking). One cached dynamic import for both consumers;
// failure resets the cache so a later open retries, and callers
// label the failure honestly instead of faking the capability.
export interface AssistModule {
  pairingQrDataUri(code: string): string;
  fuzzyRank(names: string[], query: string, limit: number): string[];
}

let assistModule: Promise<AssistModule> | null = null;

export function loadAssist(): Promise<AssistModule> {
  if (!assistModule) {
    let base = window.location.pathname.replace(/\/index\.html$/, "/");
    if (!base.endsWith("/")) base += "/";
    const url = base + "assets/assist.js";
    assistModule = import(/* @vite-ignore */ url) as Promise<AssistModule>;
    assistModule.catch(() => { assistModule = null; });
  }
  return assistModule;
}
