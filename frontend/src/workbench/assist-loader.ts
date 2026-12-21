import { lazyImport } from "./lazy-chunk";
// Shared loader for the assist lazy chunk (pairing QR + fuzzy/
// pinyin mention ranking + selfmod diff parsing). One cached
// dynamic import for all consumers; failure resets the cache so a
// later open retries, and callers label the failure honestly
// instead of faking the capability.
export interface DiffLine {
  kind: "add" | "del" | "ctx";
  text: string;
}
export interface DiffFile {
  oldName: string;
  newName: string;
  hunks: { header: string; lines: DiffLine[] }[];
  added: number;
  removed: number;
}
export interface PinyinKeys { full: string; initials: string }
export interface AssistModule {
  pairingQrDataUri(code: string): string;
  fuzzyRank(names: string[], query: string, limit: number,
    keys?: Record<string, PinyinKeys>): string[];
  parseDiff(text: string): DiffFile[];
  copyText(text: string): Promise<boolean>;
}
export interface PinyinModule {
  pinyinKeysFor(names: string[]): Record<string, PinyinKeys>;
}

let pinyinModule: Promise<PinyinModule> | null = null;

export function loadPinyin(): Promise<PinyinModule> {
  if (!pinyinModule) {
    pinyinModule = lazyImport<PinyinModule>("pinyin.js");
    pinyinModule.catch(() => { pinyinModule = null; });
  }
  return pinyinModule;
}

let assistModule: Promise<AssistModule> | null = null;

export function loadAssist(): Promise<AssistModule> {
  if (!assistModule) {
    assistModule = lazyImport<AssistModule>("assist.js");
    assistModule.catch(() => { assistModule = null; });
  }
  return assistModule;
}
