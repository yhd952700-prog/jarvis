# 全球扩展第二批分片C：React Flow / Monaco / xterm.js 逐件裁定（2026-12-19）

基线 integration `f432f7c1`，分支 `global2/frontend-libs-20261219`（隔离 sparse
worktree）。口径：满分成熟度、不要补丁重叠、工作台外观保护（菜单
工作/组织架构/连接模型/设置、用量只在设置、三区、吉祥物不变）、双引擎、
Space 后加。逐件真引入或登记暂不采用；不能真接的登记理由，不假装。
禁 CDN、Wrapper 冒充、Mock 双写；未动固定名/staging/releases/latest，
未正式发布。

## 现状证据（基线实查）

- 前端唯一组件层：`frontend/src/workbench` React 18 + TS + Vite islands，
  `vite.islands.config.ts` 为 lib IIFE 单文件，`scripts/inject-islands.mjs`
  内联注入 `ui2-clean/index.html`（基线全文 1,204,493 B）。单文件内联架构
  无代码分片/懒加载 chunk、无 worker 资产通道。
- `frontend/package.json` 运行时依赖仅 react/react-dom；三候选零命中
  （package.json、frontend/src、NOTICE、SBOM 报告 grep 实查，xterm 仅
  terminal-island 头注释与 NOTICE 的「未引入」登记）。
- 组织图：`org-stage-island.tsx` OrgView 只读树渲染，布局算法为已移植
  Paperclip layout（MIT），快照含节点坐标/边路径；无拖拽、连线、节点
  编辑需求，前端无 workflow 编辑面（frontend/src grep workflow 零命中）。
- 文件面：`files-island.tsx` 成果卡 + 只读预览（文本上限 8000 字，
  `GET /v1/files/content`），无文件编辑/写回契约面。
- 终端面：`terminal-island.tsx` 头注释已登记——后端 argv 请求/响应、
  每命令逐条 approval_id、输出服务端 ANSI 清洗；`src/computer/terminal/
  process_registry.py` 明示不做 PTY/winpty。无 pty 字节流契约。

## 体积实测（2026-12-19，scratch 目录 esbuild minify，非仓内安装）

| 候选 | 版本 | 许可证 | 实测体积 | 备注 |
|---|---|---|---|---|
| @xyflow/react | 13.1.0 | MIT（Copyright (c) 2019-2025 webkid GmbH，LICENSE 实读） | 增量 min 254,230 B / gzip 87,365 B（396,375 含 React 基线 142,145，扣除后）+ style.css 18,383 B | 依赖 zustand/classcat/@xyflow/system/react-compiler-runtime；归属链接移除须订阅（fe5 片C 审计登记） |
| monaco-editor | 0.58.0 | MIT（npm registry 核） | unpackedSize 80,070,496 B；完整包数 MB + 语言 web workers | 依赖 marked/dompurify/@vscode/diff；官方不支持移动浏览器（fe5 审计） |
| @xterm/xterm | 6.0.0 | MIT（xterm.js authors，LICENSE 实读） | min 344,163 B / gzip 87,860 B + xterm.css 7,112 B，零运行时依赖 | 需 pty 原始字节 onData/write |

体积门：现单文件全文 1,204,493 B。任一件引入即 +21%~+29%（Monaco 数倍），
且删不掉对应旧实现（见下），不通过「真替换删旧」门。

## 逐件裁定：暂不采用（登记触发条件）

### 1. React Flow（组织/流程图）— 暂不采用
只读组织树无交互编辑需求；引入后 Paperclip 布局算法仍须保留算树，
只叠一层渲染 = 重叠双写，删旧计数为 0。pan/zoom/节点形态还会动
工作台外观保护面。触发：可编辑工作流画布或组织拖拽改派需求成立时，
整替 OrgView 渲染并删旧 SVG/绝对定位渲染、登记 SBOM/NOTICE（含归属
链接义务）、双端截图零 pageerror 后才入。数据权威仍后端，React Flow
只作编辑呈现。

### 2. Monaco（文件/代码）— 暂不采用
无代码编辑面可替（只读预览）；单文件 IIFE 内联装不下懒加载分片与
语言 workers，blob worker  hack 属补丁；移动 Companion 与 Monaco
官方支持面冲突。触发：真实文件编辑面立项（后端写回契约 + 审批门）
且懒加载分片架构（非单文件注入）先行时，与 CodeMirror 6 一并比选，
整替文本预览渲染、删旧预览面。文件权威仍后端 Computer 面。

### 3. xterm.js（终端呈现）— 暂不采用
后端无 PTY：argv + 逐命令审批 + 服务端清洗输出。xterm 需要 pty 原始
字节流，装上只能把结构化历史塞进终端模拟器 = 假终端/Wrapper 冒充，
且绕开逐命令审批呈现。触发：PTY 流契约落地（双引擎 sidecar
node-pty 或等价，审批门与 Space 隔离同守）时，整替 terminal island
回滚渲染、删旧 EntryView 渲染，登记 SBOM/NOTICE，双端实拍。
终端权威仍后端，呈现层不作第二终端权威。

## 计数前后（本批零代码改动，登记文件除外）

| 指标 | 基线 f432f7c1 | 本批后 |
|---|---|---|
| frontend 运行时依赖 | 2（react/react-dom） | 2（零新增） |
| ui2-clean/index.html 全文 | 1,204,493 B | 不变 |
| innerHTML（全文 grep） | 61 | 61 |
| org/terminal/files island 行数 | 517/248/268 | 不变 |
| SBOM/NOTICE 新增义务 | — | 无（未引入任何候选代码） |
| 删旧实现 | — | 0（如实：无可删的真替换面，强装即重叠） |

与 fe5 片C（`fe5/console-global-20261219` f5c062a7）候选审计结论一致，
本批以独立体积实测 + 基线契约实查复核，不重复改其比较表文件，
串行语义合并时以本登记为准入序 7 触发条件。

## 剩余
序 7 三件待各自触发条件（可编辑画布 / 文件编辑面+分片架构 / PTY 契约）
成立后逐件真替换；触发前不预装、不占体积、不建 Wrapper。
