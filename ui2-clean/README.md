# ui2-clean — 清理版基线重做（唯一前端基线）

基线：`~/workspace/your_files/JARVIS-工作台-清理版-20261216.html`
（331930B，sha256 248aacd19b25…）。禁止在 994KB 真后端版上叠补丁；
真后端版只作功能清单参考。逐模块接回，每模块真实浏览器全点击验收后
才进下一模块。

## 文件
- `index.html` — **唯一源文件**（网关同源服务时自动 live；file:// 演示）。
  由清理版逐字复制后最小改动，改动见 JOURNAL-clean-baseline-redo-20261218。
  adapter 内嵌在本文件（标记 `/* adapter.js 内嵌`），无外置 adapter 文件。
- `sync-workbench.py` — **F-01 单源同步**：`ui2-clean/`（index.html、
  assets/、manifest.webmanifest、icons/）→ `ui2-workbench/` 运行时
  副本（网关/桌面/打包只认副本）。改前端只改本目录，改完跑
  `python3 ui2-clean/sync-workbench.py` 同步；**禁手改运行时副本**。
  `--check` 查双入口/assets/manifest/icons 漂移与 sw.js precache
  revision 是否过期（漂移非零退出；shell 改后先同步再在 frontend/
  跑 `npm run build:sw`），同步前复用 build-candidate 地基不变量校验。
  premerge 门对 UI 面 diff 做同样的双入口 blob 对账，漂移拦合并。
- `hermes.inline.js` — Hermes Agent（MIT，见 NOTICE.md）前端成熟逻辑
  移植模块源（fuzzy 搜索/重连退避/markdown 纯函数/IME 守卫），
  逐字内联进 index.html（foundation 之后），构建校验防漂移。
- `foundation.inline.js` — JarvisClean 地基源，逐字内联进 index.html
  首个 script；改地基先改此文件再同步内联（构建校验防漂移）。
- `build-candidate.py` — 构建单文件候选（注入 standalone 标记，
  预览/静态托管永不误连后端）：`python3 build-candidate.py <输出路径>`

## 地基规矩（第一模块定版）
- 唯一新全局 `window.JarvisClean`，后续模块挂 `JarvisClean.*`，
  `register()` 拒绝同名覆盖并登记冲突；禁 DOM 变更观察器；禁重复 ID
  （`JarvisClean.auditIds()`）。
- localStorage 新键必须在 foundation 的 KEYS 注册表登记归一化器；
  迁移 = 备份原文（凭证字段脱敏）+ schema 标记 + 坏字段隔离
  （`.isolated-20261218` / state._isolated），数据不丢、幂等。
- 真/演示：`JarvisClean.features` 注册表标 liveCapable，
  `featureState(name)` 给 live/demo；徽标 `#jcModeBadge` 常驻 modebar。
  模块接回真后端只改注册表。
- adapter 单接缝：模式判定只在 adapter 内（standalone 不自动 live；
  回环/网关路径同源自动 live；?live=0/1 显式；?api 仅回环/同源）。
  页面代码零 fetch、零后端路径字符串。
