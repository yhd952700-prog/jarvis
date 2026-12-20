// Pinyin lazy chunk: pinyin-pro 3.29.5 (MIT, Copyright zh-lx) is
// the sole pinyin converter. Split from the assist chunk because
// its dictionary is ~325KB: pairing QR and diff viewing must not
// pay for it. Dynamic-imported only when an @mention query is
// typed and employee names contain Chinese characters.
import { pinyin } from "pinyin-pro";

export interface PinyinKeys { full: string; initials: string }

export function pinyinKeys(name: string): PinyinKeys {
  if (!/[一-鿿]/.test(name)) return { full: "", initials: "" };
  const full = pinyin(name, { toneType: "none", type: "array" })
    .join("").toLowerCase();
  const initials = pinyin(name, {
    pattern: "first", toneType: "none", type: "array",
  }).join("").toLowerCase();
  return { full, initials };
}

export function pinyinKeysFor(names: string[]): Record<string, PinyinKeys> {
  const out: Record<string, PinyinKeys> = {};
  for (const name of names) out[name] = pinyinKeys(name);
  return out;
}
