// E0（第二步先行 Wave 1）：桌面壳身份分流（wb 控制台）。
// 桌面壳（src/desktop/native_window.py 的 DESKTOP_UA_TOKEN）在 UA 末尾追加
// `JarvisDesktopShell/<版本>`；前端只读 navigator.userAgent 认身份，不靠窗口
// 尺寸猜、不依赖查询参数（刷新、深链、重定向都不会丢）。console-src/index.html
// 的 theme-color 注释亦指向本文件。
export const DESKTOP_SHELL_UA_TOKEN = 'JarvisDesktopShell/';
export const MOBILE_MAX_WIDTH = 720;
export type ClientKind = 'desktop' | 'web' | 'mobile';
export const CLIENT_LABELS: Record<ClientKind, string> = {
  desktop: '桌面版',
  web: '网页版',
  mobile: '手机版',
};
export function detectClient(): ClientKind {
  if (
    typeof navigator !== 'undefined' &&
    navigator.userAgent.includes(DESKTOP_SHELL_UA_TOKEN)
  )
    return 'desktop';
  const w = typeof window !== 'undefined' ? window.innerWidth : 1280;
  return w < MOBILE_MAX_WIDTH ? 'mobile' : 'web';
}
// 把身份写到 <html> 的 dataset 上，供 CSS 按身份分流（下载入口仅 web 可见）。
// dataset.client：desktop | web | mobile；dataset.mode：mobile | desktop。
export function applyClientAttributes(): ClientKind {
  const client = detectClient();
  const root = document.documentElement;
  root.dataset.client = client;
  root.dataset.mode = client === 'mobile' ? 'mobile' : 'desktop';
  return client;
}
