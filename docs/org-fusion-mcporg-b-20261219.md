# 组织架构融合补强（mcporg B，2026-12-19）

基线 integration `6bd259e7`，分支 `mcporg/b-org-20261219`。
工作台样子/三区/菜单/吉祥物不变；未动固定名/staging/releases/latest。

## 实查结论（纠正实况页旧说法）

实况页称「组织图整张自绘、五家组织图代码没有移植证据」不准确：
布局与连线早已是 Paperclip `ui/src/pages/org-chart/layout.ts`
（MIT，Copyright (c) 2025 Paperclip AI，上游
`76e93e69032b5e95ea6023fbfba7c8f02b5ffb77`）的
`layoutOrganization`/`routeReportingEdges` 逐行移植，只是以手转 JS
形式埋在 `ui2-clean/index.html` 宿主页内、无类型、无单测直达，
岛只渲染宿主算好的几何快照。层级判定（扁平表建树、孤儿/环处理）
是宿主适配层 `buildOrgTree`；后端判定在
`src/workbench/store.py::_validate_parent_agent_id`（禁自指、禁环、
同 owner、重名上级拒绝、名字归一化为不可变 Agent ID），已强于
Paperclip 后端（`server/src/services/agents.ts::orgForCompany`
递归建树遇环成员直接消失；Jarvis 建树环成员提升为根、每人恰出现
一次）。后端判定本批不改。

五家逐面审：Paperclip 有完整组织图（layout+判定，MIT，目录级许可
无 ee/enterprise 涉及）；Rakazo（Apache-2.0）、Hermes（MIT）、
OpenClaw（MIT）、OpenMausBot（Apache-2.0，enterprise/ 未读）上游树
内无 org-chart 实现，无可移植面。

## React Flow 实测（不引入）

`@xyflow/react@13.1.0`（MIT）最小 Org 组件 esbuild 生产打包实测：
基线（react+react-dom+现渲染）142,472 B minified / 45,709 B gzip；
加 ReactFlow+Background+Controls 后 396,868 B / 133,295 B gzip，
增量 **+254,396 B minified（+87,586 B gzip）**，另需内联
`style.css` 18,383 B。它只替换 div/SVG 渲染层，不含树布局与层级
判定（仍需 Paperclip 布局），且 pan/zoom 视口会改变受保护的静态
缩放形态与手机滚动方式。代价不成立，改走上游判定移植+删旧面。

## 本批改动（唯一权威、删旧面）

- 新增 `frontend/src/workbench/org-layout.ts`：Paperclip layout.ts
  typed 移植（逻辑逐行，适配仅泛型 `emp` 回指与等宽卡档）+
  agents.ts 判定语义（`buildOrgTree` 孤儿/环提升为根、
  `chainOfCommand` visited+50 步上限、`isOrgRoot`、
  `showJarvisRoot`）。总负责人头判定收紧：只有结构根带「总负责人」
  角色才隐藏 JARVIS 头，成员角色提及不再误隐藏。
- `org-stage-island.tsx`：快照改为员工表+可用宽，岛内算布局/连线；
  节点 `aria-label` 带上级链（chainOfCommand 真用）。
- `ui2-clean/index.html`：删除宿主 `PaperclipOrgLayout` 手转块
  （6,102 字符），`renderOrg` 只传结构化员工快照；
  `JarvisFormat`（Paperclip utils.ts）保留并补全归属注释。
- `NOTICE.md` 归属路径更新到 org-layout.ts。
- 守卫测试更新：`tests/test_ui2_paperclip_port.py`（node 直跑 TS
  源：无重叠/边数/环安全/上级链/总负责人判定/格式化；宿主旧面
  防回潮）、`tests/test_frontend_five_islands.py`（文件清单+
  唯一权威断言）。

## 验证

- `npm run typecheck` 过；`npm run build:islands` 过
  （islands.js 348,364 B，gzip 111.66 kB），注入后
  `sync-workbench.py` 双入口 md5 一致
  `e1115452787dbc66e26ba014e63a4dd4`（1,292,217 B）。
- 桌面 1440×900 / 手机 390×844 实拍（7 人三层种子：JARVIS 头→
  2 空间负责人→4 成员+1 独立顾问）：改前改后各 7 节点 4 边、
  根头在位、点节点真跳独立聊天、零 pageerror；两端截图
  **像素级 identical**（视觉 diff = 0）。
- `pytest --noconftest tests/test_ui2_paperclip_port.py` 3 passed
  （本机 sparse 环境 conftest 缺 prometheus_client，与本批无关；
  CI 全量为准）。

## 剩余

- 宿主 `isChief`（创建草稿权限判定，含名字/角色正则）与空间页
  chief 查找仍为文本判定，属创建/空间面非组织图面，未在本批动；
  后续可按结构判定（parentAgentId）收紧并单测。
- React Flow 触发条件：组织图需要拖拽编辑/缩放画布交互时再评估，
  届时布局仍用 org-layout.ts。
