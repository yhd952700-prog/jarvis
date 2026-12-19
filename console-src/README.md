# Jarvis · 贾维斯 — 可维护前端源码 (A3 CORE)
构建: cd console-src && npm install && node scripts/stage.mjs  (产物 ../console-next/, 与 console/ 同构: index.html+assets/+theme/+PWA, theme 源在 console-src/theme/（改后跑 scripts/sync-theme.mjs 同步 dist 副本）、PWA 逐字复制)
开发: npm run dev (代理 /v1 到 127.0.0.1:8000 网关)
页面注册表: src/pages/registry.ts {id,title,lazy loader}; 导航 hash #/p/<id> + window.__jarvisNav(id); 默认面 Workbench。
绝不直接写 ../console/ (正典 dist, 切换由协调员全验后执行)。
