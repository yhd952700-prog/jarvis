// E0（第二步先行 Wave 1）：移动端底栏导航键表。
// 2026-11 Boss 定稿：底栏七项，贾维斯固定在第二项；管家页（pages/Butler.tsx）
// 已在位，导航须指向它。键用小写；'butler' 对应注册表页 id 'Butler'。
import {PAGES} from '../pages/registry';
export const MOBILE_NAV_KEYS = [
  'butler',
  'workbench',
  'approvals',
  'routines',
  'usage',
  'verification',
  'inbox',
] as const;
export type MobileNavKey = (typeof MOBILE_NAV_KEYS)[number];
export interface MobileNavItem {
  key: string;
  title: string;
  href: string;
}
export function navKeyToPageId(key: string): string {
  return key === 'butler' ? 'Butler' : key;
}
export function mobileNavKeys(all: readonly string[] = MOBILE_NAV_KEYS): string[] {
  const keys: string[] = [];
  for (const k of all) {
    if (!keys.includes(k)) keys.push(k);
    if (keys.length >= 7) break;
  }
  return keys.slice(0, 7);
}
export function mobileNavItems(): MobileNavItem[] {
  return mobileNavKeys().map((key) => {
    const pageId = navKeyToPageId(key);
    const def = PAGES.find((p) => p.id === pageId);
    return {key, title: def ? def.title : key, href: `#/p/${pageId}`};
  });
}
