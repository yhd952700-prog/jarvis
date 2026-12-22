# FRONTEND-CANON — 前端正典登记（仓库级，冲突时以本文件为准）

> 依据：《JARVIS-前端两代对齐审计》（2026-11-18）裁决与第二季 V4 落地。
> 任何前端任务派单必须写明目标树；写错树 = 返工。

## 0. 唯一权威与 console 退役登记（2026-12-19，覆盖 §1 旧正典口径）

- **唯一前端权威 = ui2**：作者源 `ui2-clean/index.html`（React islands
  组件层源在 `frontend/src/workbench`，构建注入，禁手改 bundle），
  `ui2-workbench/` 是其同步生成副本（`ui2-clean/sync-workbench.py`
  复制 + md5 断言）。网关默认入口根路径与 `/ui2` 别名同源服务 ui2；
  桌面端打开根路径。任何新功能、新页面、新资产只进 ui2，不进旧树。
- **`console/`（69 跟踪文件）与 `console-src/`（106 跟踪文件）= 旧
  驾驶舱回滚面，退役登记在案**：全引用面清单、逐项处置、删除十查
  证据状态与串行顺序见 `docs/console-retirement-20261219.md`。删除
  前只许修回滚可用性，不许加功能；§1–§3 的 dist 护栏在回滚面存续
  期间继续有效，删除批同批退役护栏与签章。
- **`/console` 旧前缀处置**：退役观察期保留——`/console/*` 恒服务
  旧包（缺失诚实 404，不拿 ui2 外壳冒充），命中全路径计数
  （分面/总计/内部外部/客户端版本/最后调用，唯一读法
  `legacy_console_observation`）；回滚 env `JARVIS_DEFAULT_ENTRY`
  已移除（patch-zero s1，残留只进观察不生效，回滚只剩 git
  历史）。删除批前置门：deletion_gate ready（满 30 天观察窗 +
  旧包在位 + 双归零，离线未知不算零）或 Hughes 裁定不等归零，
  + 老包升级/安装真机或 CI 证据；步1 落定方案见退役登记
  patch-zero 分片1 节（主树未提交删除不采纳）。删除批把
  `/console/*` 改为诚实 404（或 308 到根路径，删除批裁定），
  不留第二前端。
- **Design Tokens 唯一权威 = ui2 `:root`（84 变量，2026-12-19 分片 B）**：
  `design/tokens.json` 为其生成镜像（`scripts/generate_design_tokens.py`
  `--check` 守漂移，禁手改）；旧 console `--jarvis-*` 值在
  `console-src/src/styles/tokens.css` 与 `design/site/index.html`
  冻结不变、非权威，随旧控制台退役串行删除。吉祥物动画类唯一式
  `mascot-anim-waiting-input`（状态值 `waiting_for_input` 不变）。
- 主树他线已在途删除 `console/` 全部 69 文件（未提交工作区改动）：
  该删除归他线，本登记不重复执行；`console-src/` 与引用面清理按
  登记文件串行顺序交治理线串行合并。

## 1. 正典（旧驾驶舱回滚面，退役前有效）

- **旧发布前端 = `console/`**：自第三季 A3 批（2026-11-22）起，dist 由
  **`console-src/`（可维护源码正典，Vite + React + TS）**按 wb 的 71 选择器
  DOM 契约（`docs/frontend-dom-contract.md`）重建产出，经
  `console-src/scripts/stage.mjs` 构建并组装（主题与 PWA 文件逐字复制）。
  主标记 `wb-shell` 位于 Workbench 懒加载 chunk；主题叠加层唯一源在
  `console-src/theme/`（F-04 源码化，2026-12-19：四文件
  `jarvis-theme.css/js`、`jarvis-future-theme.css/js` + i18n 资产 +
  `assets/`），`console/theme/` 是生成副本——改主题只改源，改完跑
  `node console-src/scripts/sync-theme.mjs` 同步副本（`--check` 查漂移），
  禁手改副本；stage.mjs 亦从源复制。一切用户可见前端行为以
  这棵树为准；**dist 只许由 `console-src/` 经 stage 管线构建，仍不许从
  apps 源码重建 dist**（禁令对象不变：os 世代源码）。
- **`apps/console` = 非发布参考树（os 世代）**：已删除（2026-12-08，FULLMARKS P2 consoleos
  线；原 FROZEN.md 随树删除，禁重建，见 `scripts/verify_no_os_console.py`）。其 vitest
  测试是「os 世代源码测试，非发布物覆盖」，任何报告引用必须带此标注。
- wb 世代原始压缩 dist 已退役为构建来源：其文件保存在 git 历史（切换提交
  之前）与仓库外证据快照（`upgrade3-evidence/s3-a3-final/console-wb-dist-snapshot.tar.gz`），
  随时可回滚；A3 回植 2 项丢失件（首启时区向导、导出确认范围文案）已随
  新源码落地，销账见本文件第 4 节 A3 条目与《JARVIS-第三季-A3报告》。
- **ViewAs 只读视角是后端能力、控制台无入口**：`X-Jarvis-View-As` 头只
  在直接调接口时生效（见 `src/gateway/view_as.py`）；console-src 无
  ViewAs 开关 UI，`src/auth.ts` 的 `authHeaders` 不带该头（FULLMARKS
  Step2-Early E1 §12-4 定版，2026-12-09）。控制台要提供视角切换，须
  另起前端入口工作，不在本条口径内默示已支持。

## 2. 护栏（机器检查：`scripts/check_frontend_guardrails.py`）

| # | 护栏 | 检查 |
|---|---|---|
| 1 | 正典登记（本文件） | — |
| 2 | 禁重建断言：可达资产集含 `wb-shell` + 主题四文件齐全 | `canon` |
| 3 | 资产可达性：孤儿 chunk 报警，打包默认剔除 | `reachability --strict` |
| 4 | 指纹对账：dist 变更必须重新签章 + 在本文件第 4 节留变更说明 | `fingerprint` |
| 5 | 发布冒烟：包内 dist 冷启 + 零账号四屏截图零 pageerror（连模型一屏/未来/经典/重开，另含接口断言） | `scripts/smoke_release_ui.py` |
| 6 | 测试口径纠偏：dist 契约测试 `tests/test_console_dist_contract.py`；vitest 标注见上 | pytest 子集 |
| 7 | 成果落点双查：含前端改动的交付逐项写「落点文件 + 是否在发布物内 + 发布物内验证方式」 | 发布清单 |
| 8 | os 树已删除 | 脚本 `scripts/verify_no_os_console.py`（禁重现） |

## 3. 发布清单（打包前逐项过，缺一不发）

1. `python scripts/check_frontend_guardrails.py all --strict` 全 PASS。
2. `python scripts/verify_openapi_contract.py` PASS（后端契约与运行时一致）。
3. 打包后以包内 dist 跑 `scripts/smoke_release_ui.py`（零账号口径，
   2026-12-15 Hughes 决策：无账号/注册/登录墙）：四屏截图
   （`01-model-gate` 连模型一屏可跳过 / `02-future` 未来外观工作台 /
   `03-classic` 经典外观工作台 / `04-reopen` 全新上下文重开仍为
   连模型一屏或工作台、绝不出现登录页或首启建号）与接口断言
   （auth/config 报 account_wall=false、local-session 回环 200 且
   非回环 Origin 403、无令牌访问被拒）全过、零 pageerror；
   任一屏出现旧账号墙文案（建号/恢复码/时区向导/登录屏）即 FAIL。
   旧「未来全景 / 经典 / 登录三屏」口径已随零账号决策作废，勿复活。
4. 本次交付含前端改动时，逐项列落点双查表（护栏 7）。
5. dist 有任何字节变更：先在本文件第 4 节登记变更说明（来源、原因、验证证据），
   再用 `src/upgrade/console_contract.py::build_stamp` 重新签章
   `console/console-contract.json`（保留 `api_contract` 与 `frontend_version`，
   只刷新指纹/文件数/built_at），最后重跑第 1 项。

## 4. dist 变更账（护栏 4 留痕）

### 2026-12-22 · CI K-A · I片C theme dist 同步后补签章

- **来源**：公开 CI 50953983765 `test_dist_fingerprint_matches_stamp` 红：I片C（382e04f3）同步 `console/theme/jarvis-i18n.js`/`jarvis-theme.js` 后未重签，签章 `cb994809…` ≠ 实际 `b1f7ef90…`。
- **变更**：dist 内容零变更，仅 `scripts/resign_console.py` 刷新签章（68 文件，指纹 `b1f7ef909223c0b3b499513ab518cd91d1feaed61680b602ddc5069a8d6449f4`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`test_console_dist_contract.py` 目标例 + guardrails fingerprint 复跑（见 JOURNAL-ci-red-20261222）。

### 2026-12-19 · governance F-04 · theme overlay 源码化 + MutationObserver 注册表

- **来源**：治理分片 F-03~F-07（分支 `governance/f03f07-frontend-20261219`，基 `07e5ba16`）。theme 原只住 dist `console/theme/`，stage.mjs 从旧 dist 回拷，源码树删 dist 即不可重建。
- **变更**：theme 六文件源码化进 `console-src/theme/` 为唯一真源，`console/theme/` 降为生成副本（`console-src/scripts/sync-theme.mjs` 同步/`--check`，stage.mjs 改从源复制）；5 处 `new MutationObserver` 收敛为 jarvis-theme.js 内共享注册表 `window.__jarvisObserve` 1 处构造（同 target+options 合并分发，运行时实例 5→4，watchChat 换列表退订旧观察）；theme CSS 去重复声明 3 条（#jt-hint 被覆盖三声明）、去可证明安全 `!important` 1 条（future hover opacity），其余 174 条因压 app bundle/同族 important 保留并登记。形态不变。
- **签章**：dist theme 字节变更后 `scripts/resign_console.py` 重签（指纹见该分片 JOURNAL/报告）。
- **时态**：隔离分支提交待协调员合并，不合并 integration、不发布。

### 2026-12-17 · fix13 dist指纹重签 · i18n字典行入账后补签章

- **来源**：fix27 全量复跑 13 确定性失败之一（`test_dist_fingerprint_matches_stamp`）：`a088577c`（fix27-d）给 `console/theme/jarvis-i18n.js` 加 1 行字典条目未重签，签章 `a0bdb4a3…` ≠ 实际 `340e0cc2…`。本线（fix13-adapter-dist，基 `04001161`）按 §1 正典 `stage.mjs` 从 `console-src/` 重建，`console-next/` 与现 `console/` 逐字节一致（主题 overlay 含该 i18n 行、sw.js VERSION/预缓存对齐），证 dist 内容即当前 canonical 生成；rsync promote（排除 console-contract.json，--delete）无内容变更。
- **变更**：dist 内容零变更，仅签章刷新。
- **签章**：`scripts/resign_console.py` 重签（68 文件，指纹 `340e0cc2ba760b60e8e1ac1ce7867b323e85a526113ab744a3a5529562055970`，`api_contract=1`、`frontend_version=0.6.0-a3` 沿用），护栏与测试证据见 JOURNAL-fix13.md（programme 目录）。
- **时态**：本地分支提交待协调员合并，不合并 integration、不发布、不推送、不覆盖安装包。

### 2026-12-17 · fullaccept 分片1前端修复晋升 · voice令牌/store形状/治理守卫

- **来源**：fullaccept/frontend 分支（基线 1033d36f）真浏览器桌面1440+手机390全路由点击验收。修复：未来主题 /v1/voice/status 轮询带 X-Jarvis-Token（原每3秒401、桌面32页98次）；e4/e5/e6 store 损坏形状回退；治理页空助手编号不发请求。按 §1 正典 stage.mjs 重建并 rsync promote（排除 console-contract.json，--delete）；ui2 未碰。
- **变更**：sw.js VERSION=`FULLACCEPT-FRONTEND-20261217`、预缓存 40 assets 对齐；主题 overlay 含 voice 令牌修复。
- **签章**：resign_console.py 重签（68 文件，指纹 `a0bdb4a3…`）。
- **时态**：本地分支待合并，不合并 integration、不发布、不推送。


### 2026-12-17 · 三零账号页退役 · Members/MembersPermissions/MyAccountSecurity 删除

- **来源**：Hughes 批准「前端都没有，后端留着做什么」「查清没人用的后端就删掉」。逐接口查调用方后删旧控制台三页文件、registry 入口与 Settings/E6/Workbench 链接；专属后端端点同步删除（见 docs/jarvis-2.0-pages35-migration.md 零账号3页退役节），共用身份底座保留。按 §1 正典 stage.mjs 重建并 rsync promote（排除 console-contract.json，--delete）；ui2 未碰。
- **变更**：sw.js VERSION=`ZEROACCOUNT-RETIRE-20261217`、预缓存 40 assets 对齐，Members/MembersPermissions/MyAccountSecurity chunk 已消失；主题 overlay 逐字复制。
- **签章**：resign_console.py 重签（68 文件，指纹 `9acf36b4…`），护栏 5/5 PASS。
- **时态**：本地分支待合并，不合并 V1.0、不发布、不推送。

### 2026-12-17 · r批线3 console dist晋升 · JARVIS本体进agent选择器

- **来源**：基 integration/jarvis-2.0 @ `6d702163`，隔离分支 feature/r-jarvis-selector。根因：workbench/bots 只返回预建贾维斯 Bot 行（jarvis-bot-*、无 Space、prebuilt），本体真值 id `jarvis` 不在数据源，前端按空间+非预建过滤双重排除；后端守卫只认本体 id。后端加法暴露 `jarvis_agent` 真值（不进 bots 数组），console-src ownership lib 按全部空间语义入选（任意所选空间可选、保持/全局态不可选、预建行永不入选），payload 键集不变。按 §1 正典 stage.mjs 重建（两次构建资产名可复现；无关 chunk 归一化哈希后逐字一致，仅哈希传播）并 rsync promote（排除 console-contract.json，--delete）；ui2 连接模型页未碰。
- **变更**：sw.js VERSION=`R-JARVIS-SELECTOR-20261217`、预缓存 43 assets 对齐，console/sw.js 与 console-src/public/sw.js 逐字节一致；主题 overlay 逐字复制未变。
- **签章**：`scripts/resign_console.py` 重签后护栏复跑（见本提交）。
- **时态**：本地分支提交待协调员合并，不合并 V1.0、不发布、不推送、不覆盖安装包。

### 2026-12-17 · q批合并后二次晋升 · agent_id/scopes选择器入dist

- **来源**：q批线2（`a6047948`）agent_id/scopes 选择器入 console-src 后，协调员合并四线时按 §1 正典再次 stage.mjs 重建并 rsync promote（排除 console-contract.json，--delete），使 dist 同时含归属选择器与员工/scopes 选择器；ui2-workbench 未改。
- **变更**：sw.js VERSION=`Q-AGENT-SELECTOR-20261217`、预缓存 43 assets 对齐，console/sw.js 与 console-src/public/sw.js 逐字节一致；主题 overlay 逐字复制。
- **签章**：`scripts/resign_console.py` 重签后护栏复跑（见本提交）。
- **时态**：本地 integration 提交，不合并 V1.0、不发布、不推送、不覆盖安装包。

### 2026-12-17 · q批线1 console dist晋升 · p1旧控制台归属选择器入dist

- **来源**：基 integration/jarvis-2.0 @ `24e541c8`，隔离分支 feature/q-console-promote。p批线1（`94b95832`）归属选择器只入 console-src、dist 未晋升；本线按 §1 正典由 console-src 经 `console-src/scripts/stage.mjs` 重建（tsc+vite build 通过、两次构建资产名可复现），rsync promote 到 console/（排除 console-contract.json，--delete）。禁令对象 apps/console os 世代树已删、未触碰；ui2-workbench 未改。
- **变更**：新增 OwnershipPicker 懒加载 chunk，Connections/Vault 归属选择器三态文案（保持现有归属/全局旧条目 global_legacy/空间真值）进入已安装旧控制台 dist；assets 42→43，sw.js VERSION=`Q-OWNERSHIP-PROMOTE-20261217`、预缓存 43 assets 与真实产物对齐，`console/sw.js` 与 `console-src/public/sw.js` 逐字节一致；主题 overlay console/theme/ 四文件+i18n 逐字复制未变（diff 空）。
- **签章**：`scripts/resign_console.py` 重签（71 文件，指纹 `8b740f981e5cb26a661d224b3e0323491245b5478d7d7df1e8e0ff0279b05b41`，原 `8ac1df72…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用；护栏与测试证据见 JOURNAL-q-console-promote.md（programme 目录）。
- **时态**：本地分支提交待协调员合并，不合并 V1.0、不发布、不推送、不覆盖安装包。

### 2026-12-15 · V1.0 验收失败分簇修复 · i18n 字典补新串后重签

- **来源**：验收 700 failed 分簇修复，i18n 覆盖门禁报连模型一屏 + 一句话建 Bot 共 34 串无 EN 条目（fix6/fix7 新文案未同步字典）。
- **变更**：`console/theme/jarvis-i18n.js` DICT 新增 34 条 EN 译文（dist 内 theme 资产字节变更）；无源码逻辑变更。
- **签章**：`scripts/resign_console.py` 重签后护栏全套复跑（见本提交）。
- **时态**：本地提交待审，不合并主线、不发布、不覆盖安装包。

### 2026-12-15 · V1.0.0 修复整合（fix/v1-full-repair）· 七线合一统一重建重签

- **来源**：基 `df22c441`，依次合并 fix/v1-deploy-observability、fix/v1-audit-deploy、fix/v1-ci-deps、fix/v1-frontend、fix/v1-audit-security、fix/v1-no-account-wall、fix/v1-benchmark-batch1。fix6/fix7 双 dist rename/rename 冲突按铁律丢弃，源码语义合并（Workbench 无账号墙自动选中预建 Bot + 一句话建 Bot/starter/活动日志/用量常驻齐全）后统一重建一次（stage.mjs，tsc+vite build 通过，rsync promote 排除 console-contract.json）。
- **变更**：sw.js VERSION=`V1-FULL-REPAIR-20261215`，预缓存 42 assets 与真实产物对齐，`console/sw.js` 与 `console-src/public/sw.js` 逐字节一致；maskable 图标/favicon 方形（fix3）随源码 public/ 进入新 dist。
- **签章**：`scripts/resign_console.py` 重签后护栏全套复跑，结果见 `github-fix/INTEGRATION.md`。
- **时态**：本地提交待审，不合并主线、不发布、不覆盖安装包。

### 2026-12-15 · V1.0.0 修复线 fix/v1-frontend（B1/B2）· PWA 图标与 favicon 修正后重签

- **来源**：Hughes 令直接修复 V1.0.0，基底 `df22c441`，worktree `YHD-v1-fix3` 分支 `fix/v1-frontend`。改动前先验：`check_frontend_guardrails.py all --strict` 五项全 PASS（canon/reachability/fingerprint/dom/copy），孤儿 0、签章指纹与 dist 一致——B1 孤儿/签章缺陷在 V1 不存在，不照搬 0.6 修法；`frontend_version=0.6.0-a3` 按本文件 §3.5 沿用（打包期 stage_payload/build_release 以发布版本重新签章，freeze gate 比对的是 payload 签章）。
- **变更**（dist 字节变更三处，源码同步）：① `icon-512-maskable.png` 原与 `icon-512.png` 同文件（md5 同为 `a3450a4c…`），安卓圆形裁切会切主体；改为真 maskable（吉祥物图缩放至 338px 居中于 512 画布，主体落在 80% 安全圆内，与 `scripts/generate_pwa_icons_xiaotie.py` 的 64% 口径一致），`console/` 与 `console-src/public/` 双处同字节。② favicon 原用非方形 `jarvis-soft-companion-icon.png`（392x338）会被拉伸，`console/index.html` 与 `console-src/index.html` 改指方形 `/icon-192.png`。③ `sw.js` VERSION 升为 `V1-FIX3-20261215`（dist 已变，旧缓存名必须失效）；PWA 件（manifest/sw/splash/pwa-shot）补入 `console-src/public/` 源码侧，`stage.mjs` 不再从旧 dist 回拷 PWA 件（主题叠加层仍按正典从 `console/theme/` 复制）。
- **签章**：`scripts/resign_console.py` 重签（保留 `api_contract`/`frontend_version`，刷新指纹/文件数/built_at），随后护栏全套复跑，结果见修复日志 `github-fix/FIX3.md`。
- **时态**：本地提交待审，不合并、不发布、不覆盖安装包。
### 2026-12-15 · FIX6 无账号墙（fix/v1-no-account-wall）

- **来源**：Hughes 决定并入 V1.0.0：没有账号/注册/登录墙，删首次向导与本地账号链（白名单/待批准整条去掉），打开直达控制台、预建贾维斯 Bot 聊天自动打开，唯一关卡连模型一屏可跳过，数据目录默认不提问。
- **变更**：`console-src/src/App.tsx` 删除 Login/Wizard/IdleLock 墙，启动静默取回环本机会话直达工作台，未配模型时一屏连模型（可跳过）；`auth.ts` 删除 login/selfRegister/registerRoot，新增 localSession，401 静默重换不回登录屏；`Workbench.tsx` 自动选中预建贾维斯 Bot 打开聊天。dist 经 vite build 重建，sw.js VERSION=V1-FIX6-NO-ACCOUNT-WALL-20261215、预缓存与真实产物对齐（42 assets）。
- **签章**：随变更重签（见 console-contract.json）；api_contract/frontend_version 沿用。
- **验证**：tsc+vite build 通过；dist 无登录屏文案、含 local-session/连模型/跳过；后端回归 tests/test_no_account_wall.py 3 passed（直达/预建 Bot/远程拒绝/旧数据迁移/第一句聊天）。

### 2026-12-15 · 四家核心落地批1（fix/v1-benchmark-batch1）

- **来源**：worktree `YHD-v1-fix7`，基底 `df22c441`；对照 DS Bot/OpenBot/OpenMausBot/Rakazo 调研（`~/workspace/jarvis-ui-benchmark/`）。
- **变更**：零表单一句话建 Bot（点按即建、详细表单折叠）、空聊天起步任务面板、侧栏「活动日志」入口（TasksAudit 改名）、UsageFigure 常驻侧栏、Routines 设备时区默认。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js VERSION=FIX7-BENCHMARK-BATCH1-20261215、预缓存 41 assets 与真实产物对齐，node --check 通过。
- **签章**：build_stamp 重签（69 文件，指纹 `a49c2a974a1a97a4210090b2069a39abddc4a42042fac093cf12a69f5b9c3c8b`，原 `c91807e6…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：护栏 all --strict 五项 PASS；批1 回归测试见 FIX7 日志。候选报主线独立复核，授权前不合入整合分支。

### 2026-12-11 · Jarvis V1.0 封版收尾合线准备 · A+B 统一重建重签

- **来源**：合线克隆 `YHD-s3-v1-closeout-merge`，分支 `jarvis-v1-closeout-merge`，基底整合分支 `jarvis-step2-wave4` HEAD `805cc43d`；依次合并 A 核心数据迁移包 `eba8a012`（快进）与 B 急停七项 `77484c4b`（Hughes 2026-12-11 20:08/20:09 PST 三项裁定），并提交 `docs/STRATEGY-MATRIX-POLICY.md`（R0–R3 口径定版，引擎未实现）。
- **变更**：双候选哈希 dist rename/rename 冲突按铁律丢弃，源码/theme 语义合并（`GovernancePage.tsx`、`console/theme/jarvis-i18n.js` 双线条目齐全，node --check 通过）；统一重建一次（`console-src/scripts/stage.mjs` cwd console-src/ + rsync promote 排除 console-contract.json）；sw.js VERSION=V1CLOSEOUT-MERGE-20261211、预缓存 41 assets 与真实产物对齐，node --check 通过。
- **签章**：build_stamp 重签（69 文件，指纹 `c91807e6b77f3659ad6cb1b81a2d136ed7b02f9d13b844195b1bef70e8b946d0`，A `e6d1bc74…`/B `0e755e41…` 双候选指纹作废）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **时态**：候选报主线独立复核，授权前不合入整合分支；重建主树合入须 Hughes 单独批准，正式发布等 Hughes 最终验收。

### 2026-12-11 · Jarvis V1.0 封版收尾 A 线 · 核心数据迁移包文案与例外披露

- **来源**：V1.0 封版收尾 A 线克隆 `YHD-s3-v1-closeout-a`，分支 `jarvis-v1-closeout-a`，基底整合分支 `jarvis-step2-wave4` HEAD `805cc43d`（Hughes 2026-12-11 20:08 PST 裁定：统一称 JARVIS 核心数据迁移包 / Core Data Migration Package）。
- **变更**：`console-src/src/pages/Backup.tsx` 导出按钮/确认弹窗改核心数据迁移包口径，弹窗用户可见披露 13 类 store 整类例外 + 表级漏项 + V2.0 前归属过滤审计；`MyData.tsx`/`E6Settings.tsx` 去全量宣称改人可读归档口径；`console/theme/jarvis-i18n.js` DICT 同步 3 条。经 `console-src/scripts/stage.mjs`（cwd console-src/）重建 + rsync promote（排除 console-contract.json）；sw.js VERSION=V1CLOSEOUT-A-20261211、预缓存 41 assets 与真实产物对齐，node --check 通过。
- **签章**：随变更重签（69 文件，指纹 `e6d1bc7436e96c582aee02fa85955b6c5aa94f882c3c5b583b7835da8d4d872b`，原 `e06a1ffa…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。
- **验证**：见 V1 CLOSEOUT A JOURNAL/期末报告（六门禁/目标回归/运行时抽验；未验证项如实登记，不写 PASS）。
### 2026-12-11 · FULLMARKS V1 Closeout B · 急停七项文案如实化

- **来源**：克隆 `YHD-s3-v1-closeout-b-estop`，分支 `jarvis-v1-closeout-b-estop`，基底整合分支 `jarvis-step2-wave4` HEAD `805cc43d`；候选报主线独立复核，授权前不合入整合分支。
- **变更**：`console-src/src/pages/GovernancePage.tsx` 急停状态三态如实显示（停止请求中/已急停/运行中，含在途未确认数）、未接入执行面不受急停闸保护明示，删除「全部助手与任务都停着/全部停下」超覆盖宣称；`console/theme/jarvis-i18n.js` DICT +4 条、PATTERNS +1 条（node --check 通过）。经 `console-src/scripts/stage.mjs`（cwd console-src/）重建 + rsync promote（排除 console-contract.json）+ build_stamp 重签；sw.js VERSION=W6-20261211-estop、预缓存 41 assets 与真实产物对齐，node --check 通过。

### 2026-12-11 · FULLMARKS Step2 Wave 6 合线准备 · 三线统一重建重签

- **来源**：Wave 6 合线准备克隆 `YHD-s3-step2-wave6-merge`，分支 `jarvis-w6-merge`，基底 Wave 5 合线准备尖 `b430b4e4`；按 A（E10 `472cd323`）→ B（E24 `2ade45d3`）→ D（挂账补测 `f97a5dea`）顺序保留历史合并，C 线 E27 无提交不合。候选分支经主线独立复核后已合入整合分支 `jarvis-step2-wave4`（Wave 6 合线点 `33a499b5`，其后 449+E24 两修复合入，整合分支 HEAD 现 `bdfb4475`；控制台指纹未变）。
- **变更**：A 线无 console 改动；B 线新增品牌 `favicon.svg`（`console-src/public/` + `console/`，stage.mjs 拷贝清单同步）；D 线 Routines 500 回执常驻 + Workbench 打开电脑 hash 大小写修复（见下条 D 线条目）。合并冲突仅 `console/console-contract.json` 一处，按铁律丢弃取 HEAD 版；随后 `console-src/scripts/stage.mjs`（cwd console-src/）统一重建 + rsync promote（排除 console-contract.json）+ build_stamp 重签一次，绝不手工合并哈希资产。重建产物与合并树逐文件一致（哈希名与 D 线构建相同），sw.js VERSION=W6-20261211、预缓存 41 assets 与真实产物对齐，node --check 通过。
- **签章**：随变更重签（69 文件，指纹 `e06a1ffabb928ffa3254a09f193076114afd57cadeef7dd4bf7e04b5caf3451b`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。
- **验证**：见 Wave 6 合线准备报告（六门禁/目标回归/运行时抽验；497/498/500 已闭环；449 后经根因修复 be4867a0 真实轮次验证通过并合入整合分支，未验证项如实登记，不写 PASS）。

### 2026-12-11 · FULLMARKS Step2 Wave 6 D 线挂账补测 · 500 回执 + 打开电脑 hash 修复

- **来源**：Wave 6 D 线克隆 `YHD-s3-step2-wave6-retest`，分支 `jarvis-w6-retest`，基底 Wave 5 合线准备尖 `b430b4e4`。497/498 DOM 定性为脚本断言范围/行 locator 歧义（列表过滤正确，整页 inner_text 被月历与串联选项污染），无产品改动；500 与 Workbench hash 为产品缺陷。
- **变更**：① `console-src/src/pages/Routines.tsx` runNow 去掉 setMsg 后立即 `location.reload()`，手动运行回执常驻 status（此前回执从未可见，诊断探针 75 次轮询实证）；② `console-src/src/pages/Workbench.tsx`「打开电脑」hash `#/p/computers` 改 `#/p/Computers`（路由 id 大小写敏感，小写实测「页面不存在」）。经 `console-src/scripts/stage.mjs`（cwd console-src/）重建 + rsync promote（排除 console-contract.json）；sw.js VERSION=W6-20261211、预缓存清单刷新为本次构建真实产物（41 assets），node --check 通过。无新用户可见字符串，无 i18n DICT 变更。
- **签章**：随变更重签（68 文件，指纹 `9ceba4e25e6a7f7f86a2b2802a2d3d5dde4b7237d7789c9642274d850d86a88d`，原 `91354576…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。
- **验证**：见 Wave 6 D 线 JOURNAL 与期末报告（诊断探针 DOM 定性 + 修复后实跑重验；485/486/488/493/494 白名单阻塞、449 结果如实登记，未验证项不写 PASS）。

### 2026-12-11 · FULLMARKS Step2 Wave 5 合线准备 · 五线统一重建重签

- **来源**：Wave 5 合线准备克隆 `YHD-s3-step2-wave5-merge`，分支 `jarvis-w5-merge`，基底 Wave 4 整合尖 `71eed5a5`；按 D（security 3e80c7d9）→ C（platform 7cc8c092）→ A1（e6a f09fab3b）→ A2（e6b aa3a70a3）→ B（frontend 1abea4e9）顺序保留历史合并。候选分支，未合入 `jarvis-step2-wave4`，合线前报主线独立复核。
- **变更**：各线哈希 dist/contract/tsbuildinfo 冲突一律丢弃不手工合并；合并树源码经 `console-src/scripts/stage.mjs` 统一重建 + rsync promote（排除 console-contract.json）；sw.js VERSION=W5-20261211、预缓存清单刷新为本次构建真实产物（41 assets）。源码冲突语义合并：App.tsx 保留 A2 GlobalSearch/字体族 + B setSessionLocked/AUTH_EXPIRED_EVENT；openapi.yaml 保留 D/C 两线 schema 并集（以合并树实测为准）；本节各线条目全部保留；A2 GlobalSearch 常驻条新串补入 i18n DICT（合线语义补齐）。
- **签章**：随变更重签（68 文件，指纹 `91354576ffc3235ba4373537cdf82d588311a09689bf7b6b86cf375cbbac09ce`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。
- **验证**：见 Wave 5 合线准备报告（六门禁/目标回归/8976 运行时抽验；497/498/500 与 449 继续挂账，未验证项如实登记，不写 PASS）。

### 2026-12-11 · FULLMARKS Step2 Wave 5 C 线 · E18 tokens 单一来源 + E20 反馈与支持页

- **来源**：Wave 5 C 线（工作克隆 `YHD-s3-step2-wave5-platform`，分支 `jarvis-w5-platform`，基底 Wave 4 整合尖 `71eed5a5`）。
- **变更**：① E18 `console-src/src/styles/tokens.css` 改为由 `scripts/generate_design_tokens.py` 从 `design/tokens.json` 生成（token 值与 Wave 3 定版逐项一致，仅注释头与排序变化）；② E20 新增 `console-src/src/pages/Support.tsx`（反馈提交 → 工单生成、工单列表、关闭工单，接 `/v1/support/*`），`registry.ts` 注册 `Support`；`console/theme/jarvis-i18n.js` DICT +8 条。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物（41 assets）。
- **签章**：随变更重签（68 文件，指纹 `3f428ff280e98f46cdaceb45eaee71cbfb589df7bb9e8b8881d4d9a08bc4e9c4`，原 `7dc60f6a…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 67 → 68（新增 Support chunk）。
- **验证**：见 Wave 5 C 线 JOURNAL 与期末报告（六门禁 + 真实网关 8974 运行时验证；未验证项如实登记，不写 PASS）。
### 2026-12-11 · FULLMARKS Step2 Wave 5 A1 线 E6 子批 2（526–550）

- **来源**：同子批 1 线，基底子批 1 提交 db0737d8。
- **变更**：VaultSection.tsx（搜索/分类/锁定/掩码导出/生成强密码/强度/自动填充）；Usage.tsx（曲线/日报/预测/对比/导出 CSV+JSON/免费额度与充值明示未接入/账单历史/发票说明/成本分摊/省钱报告）；后端 vault status/lock/unlock/generate-password/strength/export + q 搜索、usage report 端点。stage 重建 + assets/index 定点 promote，sw 预缓存刷新。
- **签章**：随变更重签（见 console-contract.json）。
- **验证**：见 JOURNAL/期末报告。


### 2026-12-11 · FULLMARKS Step2 Wave 5 A1 线 E6 子批 1（501–525）

- **来源**：Wave 5 A1 线（克隆 YHD-s3-step2-wave5-e6a，分支 jarvis-w5-e6a，基底 71eed5a5，指纹 7dc60f6a…）；例行程序 501–510 + 技能商店 511–525。
- **变更**：Routines.tsx（跳过下一次/删除/分享+导入/条件/串联/通知/静默/花费显示）；CapabilityCenter.tsx（搜索/分类/我的技能/排行榜/作者/权限/评分评论/试用核对/卸载/花费未知价明示）；后端 routines e6_json + skip-next/share/import-share、skills rating 端点。经 stage.mjs 重建，assets+index.html promote（配额下 png/theme 未重写、原样保留），sw.js 预缓存清单刷新。
- **签章**：随变更重签（见 console-contract.json）；api_contract/frontend_version 沿用。
- **验证**：见 WAVE5-E6A JOURNAL/期末报告（门禁与 Playwright 实测后补记）。
### 2026-12-11 · FULLMARKS Step2 Wave 5 A2 线 E6 子批 2（576–600）

- **来源**：Wave 5 A2 线 E6 子批 2（同克隆/分支，基底子批 1 提交 `85bb69e5`）；搜索与任务 25 项（路线图第十四批短名口径）。
- **变更**：`console-src/src/components/GlobalSearch.tsx` 新建并挂入 App（576 常驻搜索框、577 建议、578 来源筛选、579 历史、580 收藏、581 高级/精确匹配、582 预览、583 跳转、584 Ctrl/⌘ 快捷键、585 搜索不到空态；后端 bots/sessions/files/memory 四路搜索）；`pages/TasksE6.tsx` 新建，registry 的 TasksAudit 入口改指它（586 日历、587 筛选、588 排序、589 详情、590 进度条、591 取消、592 重试、593 优先级仅本机、594 截止仅本机、595 提醒发控制台通知、596 分配、597 历史、598 统计、599 搜索、600 CSV/JSON 导出；底部保留审计摘要）；`styles.css` 搜索/日历/进度条样式。经 stage.mjs 重建 + rsync promote（排除 console-contract.json）。
- **签章**：随变更重签（67 文件，指纹 `f3e798bb9cba82c2b459f981a822bedd68ee740c3305d44b8cd857c7a8afa6b4`，原子批 1 `08c32853…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：护栏 5/5、OpenAPI 753 paths 0/0、i18n 0/0/0、对比度 27/27、tsc 0 错、npm test 6 pass、pytest 16 passed（E6 通知 2 + 任务台账 14）；Playwright `scripts/e6b_check.py s2`（8972 真实网关，种子任务直插台账 sqlite、余皆真实 API/UI）31/31 PASS、零 pageerror，报告 `FULLMARKS-w5-e6b-s2-report.json`。

### 2026-12-11 · FULLMARKS Step2 Wave 5 A2 线 E6 子批 1（551–575）

- **来源**：Wave 5 A2 线 E6 子批 1（工作克隆 `YHD-s3-step2-wave5-e6b`，分支 `jarvis-w5-e6b`，基底 Wave 4 整合 `71eed5a5`）；账号/设置/通知 25 项（路线图第十四批短名口径）。
- **变更**：`console-src/src/lib/e6store.ts` 新建（仅本机偏好：日期格式/字体族/快捷键/通知声音/邮箱/反馈/搜索历史收藏/任务标注）；`pages/E6Settings.tsx` 新建并挂入 Settings（551 账号入口、556 通知设置、557 日期格式、558 时区指引、559 字体、560 快捷键、561 数据、562 隐私、563 关于、564 检查更新指引、565 反馈仅本机）；`pages/MyAccountSecurity.tsx` 重写（552 自助改密、553 TOTP 状态/设置确认/关闭/备用码、554 登录设备=当前会话+登录审计、555 退出登录/全部设备）；`pages/Notifications.tsx` 重写（566 列表、567 已读、568 删除、569 全部已读、570 筛选+搜索、571 声音、572 免打扰、573 浏览器通知许可、574 邮件未接入明示、575 记录导出）；后端 `src/gateway/a2a.py` 新增通知删除/全部已读端点 + openapi.yaml 登记；`App.tsx` 应用字体族。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）。
- **签章**：随变更重签（67 文件，指纹 `08c328532cd7a501f667da5d22d65246787df05ee65fcc06e4129708def297a8`，原 `7dc60f6a…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：护栏 5/5、OpenAPI 753 paths 0 幽灵/0 缺失、i18n 0/0/0、对比度 27/27、tsc 0 错、npm test 6 pass、后端单测 `tests/test_e6_notifications.py` 2 passed；Playwright `scripts/e6b_check.py s1`（8972 真实网关）27/27 PASS、零 pageerror，报告 `FULLMARKS-w5-e6b-s1-report.json`。
### 2026-12-11 · FULLMARKS Step2 Wave 5 B 线 · P2(a) 自动刷新（W4M-9）+ P2(e)② 未来舞台重叠

- **来源**：Wave 5 B 线（工作克隆 `YHD-s3-step2-wave5-frontend`，分支 `jarvis-w5-frontend`，基底 Wave 4 整合尖 `71eed5a5`）；P2(a) 按主线裁定 W4M-9 五问，P2(e)② 宽度方案本线选定（舞台右移 + 窄桌面缩列 + 小桌面藏舞台）。
- **变更**：① P2(a)：`console-src/src/auth.ts` 新增 `authFetch`/`refreshSession`——401 后单飞刷新一次、原请求重试一次，无到期前定时器；成功静默，网关拒绝刷新清会话派发 `jarvis:auth-expired` 回登录，网络层失败不清会话下次再试；离席锁定时绝不刷新（锁标志与 `jarvis:session-locked`/App 锁状态同步，解锁清位）；记住我（localStorage）与仅本标签页（sessionStorage）同等续期、回写保持原存储类型，登录页新增记住我勾选（默认勾选），解锁回写不再升级仅本标签页会话；`loadSession` 在 access 过期但 refresh 有效时保留会话。`api.ts`/`lib/api.ts`/`apiFaces.ts` 与 9 个直连 fetch 文件全走 `authFetch`（例外：登出、`/v1/ready` 无鉴权探针）。② P2(e)②：`console/theme/jarvis-future-theme.css` 舞台 `left:366px→658px`（聊天列右缘 644+14，1440×900 交叠 24339px²→0），1100–1400px 窄桌面带 rail 240/聊天列 252+320/舞台与 strip left 586，1100–1199px 藏舞台；`api.ts` 主题切换存储值变化时 reload（classic 重载后切未来须重载才建舞台/#jf-tabs 的关联缺陷），`getTheme` 默认 future 与 overlay 一致。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js VERSION=W5-20261211、预缓存清单刷新为本次构建真实产物（40 资产）。
- **签章**：随变更重签（67 文件，指纹 `ec2fbb0c8d698c660ace79e4a5e08ed29b4ea955c5e70183893a14a64991f2ac`，原 Wave 4 合线 `7dc60f6abe3f66ca6f5f82c9a26645e854251c6af85e3eabee54b1ed1a5f14b4`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-11T12:41:56Z）。文件数 67 不变。
- **验证**：护栏 5/5（canon/reachability/fingerprint/dom/copy）；tsc --noEmit 0 错；`tests/w5_auth_refresh.test.mjs` 真执行 auth.ts 11/11；`tests/test_w5_frontend_p2.py` 7/7；主题 JS `node --check` 通过。运行时探针（8973 真实网关：刷新全场景 + 几何两态/重载/选 Bot/窄视口 + 截图）见 Wave 5 B 线 JOURNAL 与证据归档。

### 2026-12-10 · FULLMARKS Step2 Wave 4 C 线 · E17 多用户控制台（成员/权限/共享线程）

- **来源**：Wave 4 C 线 E17（工作克隆 `YHD-s3-step2-wave4-platform`，分支 `jarvis-w4-platform`，基底 Wave 3 合线尖 `aaac423b`）；后端成员/权限/共享线程已在，接线真实前端。
- **变更**：`console-src/src/pages/Members.tsx` 重写（`GET /v1/accounts` 真实成员表：principal / status / permissions / created_at，链到权限页与共享线程）；`MembersPermissions.tsx` 重写（成员选择 + 当前权限 + `GET /v1/accounts/roles` 的 scopes 复选 + 角色预设参照，保存按 grant/revoke 差量调 `PATCH /v1/accounts/{principal}/permissions`）；`SharedThreads.tsx` 新建（包既有 `SharedThread` 组件）；`registry.ts` 注册 `SharedThreads`；`console/theme/jarvis-i18n.js` DICT +8 条（Save permissions / No direct members yet / Current permissions / Role presets / No permission changes needed / Pick a member first / New member / View roles）。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）。
- **签章**：随变更重签（66 文件，指纹 `36fef4bb00758a2f6af818f753496cab8daa46d224e46b72e2f5c3fde1239af9`，原 `2eaf65b4591d02c2…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`（2026-12-10T12:27:33Z）。文件数 64 → 66（新增 Members / MembersPermissions / SharedThreads 三个 chunk）。注：首签指纹 `ca045004…` 后，Playwright 复核发现 Members.tsx「新建成员」错指根注册端点（`/v1/accounts/register`，已初始化时 409），已改为真正成员创建端点 `POST /v1/accounts`（principal + display_name + role，返回一次性激活码）并重建重签为本指纹。
- **验证**：护栏 5/5、OpenAPI 验证（751 paths，0 ghosts / 0 missing；新增 `/v1/offline/*`、`/v1/external-plugins/*` 路由已进 openapi.yaml）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass；`scripts/e17_members_check.py` Playwright PASS（成员空态 → 建成员后表行可见 → 权限 UI 授予后重载仍在 → 共享话题 UI 创建后列表与详情均可见，报告 `FULLMARKS-w4-e17-report.json`）。
### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 1（401–425）+ walk7 四 FAIL 根因修

- **来源**：Wave 4 B 线 E5 子批 1（工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底 Wave 3 合线尖 `aaac423b`）；上一任执行员因运行环境重启中断，子批 1 未提交；接替后先复核 walk2–walk7 日志与工作树，再修 walk7 四 FAIL 后重建重签。
- **变更**：① `console-src/src/pages/Workbench.tsx`：E5 子批 1（401–425）侧栏与消息区（搜索/宽度记忆/颜色/头像换图/在线状态/未读数/拖拽换组/分组改名/颜色/折叠全部/新建分组/隐藏/置底/快捷键/通知点/滚动定位/排序/新建入口常驻/收起动画/双击重命名/时间戳/复制/删除未接入/编辑未接入/收藏）+ 新 `console-src/src/lib/e5store.ts`（`jarvis.e5.v1` 本机持久化，UI 明示仅本机）；walk7 根因修：`loadBots` 瞬时失败绝不清空侧栏（保持旧列表与旧未读角标，3 秒后重试一次）、`copyMsg` 先变“已复制”态再写剪贴板（剪贴板权限挂起不卡 UI）、搜索谓词抽为 `matchQ` 并覆盖最近使用/置顶对话/已隐藏/置底/已归档五处辅助区段（此前只主列表过滤，辅助区段漏 Bot 名）。② `console/theme/jarvis-i18n.js` DICT +39 条（子批 1 新串 36 + 漏补 3：取消置底（仅本机）/置底到侧栏底部（仅本机）/收藏仅保存在本机）；`console-src/src/styles.css`：E5 侧栏样式（拖拽条/暖白与冰川蓝底色/未读角标/在线文字/分组颜色点/置底区/改名行）+ 侧栏 `transition: width .25s`。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物。
- **签章**：随变更重签（64 文件，指纹 `321edb5d5c041100d5660737f9c9369acbff089eb1b4736749bd112e61e24c5c`，原 Wave 3 `2eaf65b4591d02c2…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`（2026-12-10T14:58:12Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s1h2.log`）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 1 走查 walk8（`w4-e5s1-walk8.log`）54 PASS / 0 FAIL / 零 pageerror，子批 1 已提交 `ea86acc3`；根因复现脚本 `w4-tools/w4-debug-406-425.py`（`w4-debug-406-425.log`）：406 角标在隔离复现中出现（2 处：最近使用 + 主列表）、425 收藏即时与重选后均在、422 已复制态 0–1200ms 在位、401 在 bots 未加载完成时曾见空态（佐证 loadBots 失败即清空是 walk7 401/406 的共同根因）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2（426–450）

- **来源**：Wave 4 B 线 E5 子批 2（工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底子批 1 提交 `ea86acc3`）；聊天区与详情面板打磨 25 项。
- **变更**：① `console-src/src/pages/Workbench.tsx`：聊天区（426 对话置顶消息/427 对话备注/428 对话归档/429 对话分享/430 对话打印/431 输入框放大/432 输入框字数/433 换行发消息/434 输入框提示/435 表情回应/436 消息翻译未接入/437 消息朗读/438 代码块复制/439 表格导出/440 图片放大/441 图片下载/442 文件预览/443 链接预览/444 语音消息未接入/445 视频消息未接入）+ 详情面板（446 画像编辑走 PATCH/447 简介只读/448 创建时间/449 任务数与 451 平均花费走 GET /v1/a2a/usage/bot/{id}/450 成功率按例行程序最近运行成功占比/452 最近活跃取 last_message/453 详情页标签/454 技能列表/456 电脑状态已有/457 打开电脑跳转/458 声音设置读后端 + 阈值 PUT + 本机音量/459 语言设置链入设置页/460 问候语已有/461 回复长度提示词方式/462 记忆开关提示词方式/463 记忆清理走 DELETE 端点/464 Bot 停用仅本机/465 Bot 删除已有）。② `console/theme/jarvis-i18n.js` DICT +110 条、PATTERNS +5（成功率/删标签/朗读失败/输入框提示/预览失败）；`scripts/i18n_coverage.py` DYNAMIC_PATTERNS +6。③ `console-src/src/styles.css`：代码块/置顶区/备注面板/放大输入框/停用置灰/图片放大与文件预览弹窗/打印时隐藏聊天头。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物。
- **签章**：随变更重签（64 文件，指纹 `f5d7e4459ab4b1876ba25205aeb46e3d9fddb67c3d77129a31a674b599e23ee5`，原子批 1 `321edb5d5c041100d5660737f9c9369acbff089eb1b4736749bd112e61e24c5c`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T15:21:04Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2.log`）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk8（`w4-e5s2-walk8.log`）73 PASS / 3 FAIL（RESULT: FAIL；3 项均为轮次依赖未验证——前置等模型回复、437 朗读无 bot 消息可读、449 用量接口 calls=0，根因见 NOTES walk8 终盘节；裁定 W4M-3 附条件接受为子批 2 提交依据）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 附件芯片丢失修复（440–442）

- **来源**：Wave 4 B 线 E5 子批 2 续接执行员纯代码定性：walk1 第 4 跑 440/441/442 FAIL 的代码复核——`sendNow` 乐观消息确带 attachment、`attChip` 渲染无误，芯片消失的唯一页内路径是 `loadHistory(0)` 整表替换后 `mapHistory` 丢 attachment（服务端历史行只有 role/content/created_at，无附件字段；迟到/重试的 loadHistory(0) 在网关 degraded 时可落在发送后 1.5s 窗内，另切 Bot/刷新亦丢芯片）。修法见下。
- **变更**：① `console-src/src/lib/e5store.ts`：新增 `msgAtts`/`setMsgAtt`（附件 {name,path} 按会话存本机，键 = msgKey(乐观消息文本)，沿用 `jarvis.e5.v1` 仅本机口径）。② `console-src/src/pages/Workbench.tsx`：`sendNow` 发送时存附件元数据；新增 `stripAttSuffix`（剥离服务端文本尾部附件后缀行，正则用 Unicode 转义以避开 i18n 静态串检查）/`rehydrateAtts`（loadHistory 后按剥离后缀的消息键回填）/`mergePrevAtts`（整表替换时与内存中乐观消息合并）；`loadHistory` offset 0 与加载更早两分支均回填；`recoverInflight` 中断恢复补回的 user 消息亦带回附件。无新增 UI 字符串。
- **签章**：随变更重签（64 文件，指纹 `5fc99457f0e8cb5d082ced3cfb29672592e47b645853d94486da30b48fb4d4bd`，原子批 2 `f5d7e4459ab4b1876ba25205aeb46e3d9fddb67c3d77129a31a674b599e23ee5`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T17:29:54Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2f.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk2 待跑（先附件隔离复现 `w4-tools/w4-e5s2-attach-debug2.py`，再全量 `w4-tools/w4-e5s2-playwright.py`）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 续修（recoverInflight 同条判定剥附件后缀）

- **来源**：walk2 第 2 跑 54 PASS / 9 FAIL 的代码复核——`recoverInflight` 的同条判定直接比较服务端正文与在途文本，附件消息的服务端正文多一行附件后缀（sendNow 只把后缀发给服务端，乐观文本无后缀），比较恒为假，导致 loadHistory(0) 后重复补一条 user 消息并误贴「上一条回复中断」提示。修法见下。442 预览按钮缺失本身未由此解释，walk3 诊断待定。
- **变更**：`console-src/src/pages/Workbench.tsx`：`recoverInflight` 同条判定先 `stripAttSuffix` 再比较（相等或任一包含即同条），附空串 guard；注释同步说明后缀情形。无新增 UI 字符串。另走查脚本 `w4-tools/w4-e5s2-playwright.py` 加固：`bot_id()` 三次重试 + aid/usage 原始值打印、440/442 失败时 dump（composer 文本/末条 HTML/本机附件表/在途记录）、458 保存失败重试一次并记 profileMsg、463 记忆 POST 原始响应打印、457 回工作台后 Bot 行轮询 120s（walk2 行 476 在 load 9.17 下 30s 超时崩溃）。
- **签章**：随变更重签（64 文件，指纹 `c3b6d39af828b830f417b876affdd0527bec64c604f4fbd7a217cfea472b4c0e`，原 e5s2f `5fc99457f0e8cb5d082ced3cfb29672592e47b645853d94486da30b48fb4d4bd`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T18:56:08Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2g.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk3 待跑（脚本 `w4-tools/w4-e5s2-playwright.py` 已加固）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 续修二（loadDetail 拉取加固）

- **来源**：walk3 探针结论——PUT /v1/voice/settings、GET 记忆列表、GET 文件下载三端点直调全部 200（探针网关 8961，数据目录为 walk3 副本）；walk3 的 458/463 列表/442 弹窗三 FAIL 均非后端缺口。剩余产品侧脆弱点：`loadDetail` 四路拉取均用无超时 `api()`，单次失败即清空（记忆 `setMemory([])`、语音 `setVoiceSettings(null)`），高负载下一次瞬时失败即空白列表/选择框消失（walk7 loadBots 同类已修）。
- **变更**：`console-src/src/pages/Workbench.tsx`：`loadDetail` 的记忆 GET 与语音设置 GET 改走 `apiTransient`（45s 超时、3 次、5s 退避、只重试 503/502/504/429/网络失败）；最终失败时不清空/不置空，保持旧值、下次选 Bot 再拉。无新增 UI 字符串。另走查脚本 `w4-tools/w4-e5s2-playwright.py` 加固：`check()` 打印包 try 且每行追记 `/tmp/w4-e5s2-walk-backup.log`（配额风暴致日志写失败不再杀死走查）、442 弹窗失败 dump 弹窗文本、458 诊断改抓声音设置段落。
- **签章**：随变更重签（64 文件，指纹 `2c95a1426c63b6704872cb9cc4c4db4028029b26fd0a2facd9ee99112335aa93`，原 e5s2g `c3b6d39af828b830f417b876affdd0527bec64c604f4fbd7a217cfea472b4c0e`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T19:21:50Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2h.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk4 待跑。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 续修三（上传超时重试 + 语音 PUT 超时 + 侧栏取列表超时）

- **来源**：walk4 诊断定性——442 文本上传 30s 轮询未出芯片且本机附件表只有图片条目、末条消息无芯片，证实是上传 POST 在负载下挂起超 30s（无超时无重试，静默无芯片，消息按无附件发出）；458 两次 PUT 均未见成功回执且 profileMsg 为空（挂起而非报错）；457 回工作台后 Bot 行 120s 未出（loadBots 的无超时 GET 挂起即永不重试，侧栏永久空白）。
- **变更**：`console-src/src/pages/Workbench.tsx`：① `uploadAttach` 加 30s 超时（`AbortSignal.timeout`，presave 同款）+ 失败重试一次（2s 间隔）；新增 `uploadSeqRef` 序号——新选文件与 `sendNow` 取走附件时均作废在途上传，迟到回包不再把旧附件贴到后一条消息。② `saveVoiceThreshold` 的 PUT 改走 `apiOnce`（30s 超时），挂起变可见报错、可重试。③ `loadBots` 取列表改走 `apiOnce`（15s 超时），原 3 秒单次重试保留。无新增 UI 字符串。另走查脚本加固：图片/文本上传轮询 30s→90s、记忆列表轮询 120s→180s（loadDetail apiTransient 最长约 145s）+ 失败 dump 记忆区文本、用量 GET 三次重试并打印原始状态。
- **签章**：随变更重签（64 文件，指纹 `e5b497ef5a40d3c5480119da48e3da726e19e0cd7df2dfaa42e98e565af1d1ff`，原 e5s2h `2c95a1426c63b6704872cb9cc4c4db4028029b26fd0a2facd9ee99112335aa93`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T19:43:41Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2i.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk5 待跑。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 续修四（新发送取消上一条未完成流）

- **来源**：walk2–walk5 的 442 上传挂起、458 PUT 挂起、463 列表不加载、457 回切 Bot 行不出的共同根因——无 Key 时聊天流永不结束，每发一条即多占一条浏览器连接；约 10 条后占满 Chrome 每源 6 连接上限，后续一切浏览器请求（上传/PUT/GET）排队挂起。探针佐证：3 条流未决时 PUT 仍 200（未占满），走查中后期（9–10 条流未决）则全部挂起。另 walk5 的 442 文本上传在 30s 超时 + 重试 + 90s 轮询后仍失败，与该机制一致。
- **变更**：`console-src/src/pages/Workbench.tsx`：① 新增 `streamCtlRef`；`sendNow` 开头取消上一条未完成的流并建新控制器，流请求带 `signal`。② `fetchWithRetry` 遇主动取消（signal 已 abort 或 AbortError）直接抛出，不重试、不刷重连提示。③ 被取消的流在 catch 中静默收尾（不刷错）；finally 只有当前流才清 thinking/计时器，避免旧流收尾冲掉新流状态。行为变化：同一会话内新发消息会取消上一条未完成的回复（标准聊天行为），被取消的回复不再到达；该行为即为走查与日常使用下连接池不再被占满的保证。无新增 UI 字符串。
- **签章**：随变更重签（64 文件，指纹 `89da51bec29b7776030ec7a3322f05286b23025e7364218637010e0b294f06aa`，原 e5s2i `e5b497ef5a40d3c5480119da48e3da726e19e0cd7df2dfaa42e98e565af1d1ff`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T19:54:19Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2j.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk6 待跑。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 2 续修五（loadBots 有界重试）

- **来源**：walk7 在重载后点 Bot 行处 30s 超时崩溃（行 230）——网关存活（审计锁 1.4–2s），但重载后 `loadBots` 的 GET 两次未成即停，侧栏永久空白；走查此前已在行 476 同症崩溃两次。e5s2i 的 15s 超时只修了挂起，单次 3 秒重试仍不足。
- **变更**：`console-src/src/pages/Workbench.tsx`：`loadBots` 失败改有界重试（3/6/12/24 秒退避，最多 4 次；成功清零计数），仍失败则保持旧列表、不清空（walk7 口径不变）。无新增 UI 字符串。另走查脚本加 `click_bot_row` helper（三处直接点 Bot 行改为轮询 120s 再点，行不出记 FAIL 不崩溃：初始重载、463 段、刷新后）。
- **签章**：随变更重签（64 文件，指纹 `8a343ba3db0f1ba22748dbf9677537c6ae77f68992ab13d95704abf2c91d9fb6`，原 e5s2j `89da51bec29b7776030ec7a3322f05286b23025e7364218637010e0b294f06aa`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T20:33:09Z）。文件数 64 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s2k.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 2 走查 walk8（`w4-e5s2-walk8.log`）73 PASS / 3 FAIL（RESULT: FAIL；3 项均为轮次依赖未验证——前置等模型回复、437 朗读无 bot 消息可读、449 用量接口 calls=0，根因见 NOTES walk8 终盘节；裁定 W4M-3 附条件接受为子批 2 提交依据，子批 2 已提交 `e65bbe44`）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 3（451–475）

- **来源**：Wave 4 B 线 E5 子批 3（工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底子批 2 提交 `e65bbe44`）；审批中心打磨 10 项新实现 + 451/452 记账 + 453–465 回归复核。
- **变更**：① `console-src/src/pages/Approvals.tsx`：466 筛选（类型下拉 + 关键词，本机过滤）/ 467 排序（剩余时间最短优先 / 风险优先，本机排序）/ 468 详情（GET /v1/approvals/{id}，回 approval + steps + audit）/ 469 附件禁用未接入（后端暂无审批附件字段）/ 470 备注走 e5store.approvalNote（仅本机）/ 471 模板走 e5store.approvalTemplates（存为模板 + 选模板填原因，仅本机）/ 472 新建规则禁用未接入（无新建规则端点；列表/撤销/apply-rules 真实）/ 473 额度提醒（显式查 GET /v1/a2a/usage/caps/{bot_id}，预警比 0.8；先查待批关联 Bot，无关联时查全部 Bot；已到上限时后端会发一条到上限通知）/ 474 委托即审批人切换（E4 358 已有，无改动）/ 475 到期时间展示（fmtRemain 已有，无改动）。② `console/theme/jarvis-i18n.js` DICT +47 条（子批 3 新串 46 + 回退说明 1）。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物。注：e5store 被 Workbench 与 Approvals 两页引用，构建拆出共享 chunk `console/assets/e5store.js`，文件数 64→65。
- **签章**：随变更重签（65 文件，指纹 `f259a5a5b3227d0a4accc1ffe2315b6aed12007a14315afc343a0a72fbf58159`，原子批 2 `8a343ba3db0f1ba22748dbf9677537c6ae77f68992ab13d95704abf2c91d9fb6`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`（2026-12-10T21:09:20Z）。文件数 64→65（新增共享 chunk e5store.js）。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s3.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 3 走查 walk1a（`w4-e5s3-walk1a.log`，300s bootstrap 变体）16 PASS / 4 FAIL、20/103 后在 428 段崩溃——4 FAIL 同根环境原因（网关 POST /v1/workbench/bots 响应 >20 秒致客户端超时，服务端实已 3 次落库；侧栏未渲染 A 行致下游 3 项 FAIL + 恢复点击无守卫崩溃），无产品缺陷；前置等模型回复 PASS（轮次完成 + 用量记账已证）；466–475 审批段 0/10 未跑，列为待复核项（子批 4 走查时顺手重跑、合线前补验）。轻量 API 探针（`w4-e5s3probe.log`）验证两处端点形态：GET /v1/a2a/usage/caps/{bot_id} 200（含 capped/warning/cap_usd/cost/usage_ratio 五字段；未设上限态 cap_usd null、capped false、warning false、usage_ratio null）、GET /v1/approvals/{不存在的id} 404（approval_not_found，路由已接线）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 E5 子批 4（476–500）

- **来源**：Wave 4 B 线 E5 子批 4（工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底子批 3 提交 `848285f5`）；审批催办/声音/震动 + 电脑全屏/缩放/多窗口/剪贴板/键盘/鼠标/声音/网络/存储/清理/快照/共享/截屏历史/日志/时区 + 例行程序模板/分组/搜索/导出/失败重跑。
- **变更**：① `console-src/src/pages/Approvals.tsx`：476 催办禁用未接入（后端暂无催办端点）/ 479 审批声音（e5store.approvalSound；待批数新增时 WebAudio 蜂鸣，仅本机）/ 480 审批震动（e5store.approvalVibrate；待批数新增时 navigator.vibrate，仅本机）；477 统计、478 拒绝原因已有，无改动。② `console-src/src/components/LiveComputer.tsx`：481 全屏（容器 requestFullscreen，本机）/ 482 缩放（e5store.computerZoom，CSS zoom 75–150%，本机记忆）。③ `console-src/src/pages/Computers.tsx`：483 多窗口 / 484 剪贴板 / 487 声音 / 489 存储 / 490 清理 / 491 快照 / 492 共享禁用未接入（无对应 actions 种类或端点）；485 键盘（key_press/key_text）/ 486 鼠标（mouse_click/mouse_move）/ 488 网络（browser_navigate 打开网址）走 actions 端点，与 371 截图同口径（白名单默认拒绝时 UI 如实返回拒绝，活体无法验证）；493 截屏历史（审计按 kind=screenshot 过滤渲染）；494 日志已有，本轮修审计时间渲染用 ts 字段（原 created_at/detail 键不存在）；495 时区（e5store.computerTz，审计时间按此时区显示，仅本机）。④ `console-src/src/pages/Routines.tsx`：496 模板（e5store.saveRoutineTemplate / routineTemplates，存为模板 + 从模板创建，仅本机）/ 497 分组（e5store.setRoutineGroup / routineGroup，每行分组指派 + 分组过滤，仅本机）/ 498 搜索（名字 / 指令本机过滤）/ 499 导出（列表导出 JSON 下载，本机）；500 失败重跑已有（runNow 走 POST /v1/routines/{id}/run），无改动。⑤ `console/theme/jarvis-i18n.js` DICT +6 条（479/480/476 新串）。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物。
- **签章**：随变更重签（65 文件，指纹 `39fa157dc8f2bab9e4df6b8770f87e492d0dd1fc6494884b9fe40e24ebc47e67`，原子批 3 `f259a5a5b3227d0a4accc1ffe2315b6aed12007a14315afc343a0a72fbf58159`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T23:42:50Z）。文件数 65 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-e5s4.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 通过；Playwright 子批 4 走查 walk1（`w4-e5s4-walk1.log`）30 PASS / 12 FAIL、42/130 后在 461 段崩溃——12 FAIL 同根环境原因（建 Bot POST 服务端 6 次落库、客户端 20 秒超时误报；侧栏未渲染 A 行；上传 POST 90 秒未完成；200 秒无模型回复），无产品缺陷；437 朗读 PASS。walk2（`w4-e5s4-walk2.log`，加固后脚本：api_call 60 秒 + 详情段守卫）34 PASS / 11 FAIL、45/130 后在 466 入口崩溃（两待批卡已建，Approvals 页渲染 120 秒未出）；建 Bot A/B 均 PASS；437 朗读再次 PASS；466–475 UI 与 476–500 仍 0/35 未跑，列为待复核项（合线前补验）。轻量 API 探针（`w4-e5s4probe.log`，rc=0）五组全绿：例行程序建两条 + 列表双双在位 + 手动跑 success（已发到聊天）、审批卡创建 201 + 详情 200 + 汇总 200（pending 1、by_status/by_kind/by_reversibility 齐全）、额度设置 200 + 读取 200（cap_usd 100.0、五字段齐全）、建桌面会话 403 whitelist_denied。裁定 W4M-6（2026-12-10 16:5x PST）：选附条件提交、不另派第三次 walk1（两次走查均死于同一前沿，脚本已加固仍未越过，第三次为同一环境抽奖）；待复核项（466–475 UI、476–500 UI、449 用量）记未验证，绝不写 PASS，合线前补验。W4M-3 三项终态：前置等模型回复已验证通过（s3 walk1a PASS）、437 朗读已验证通过（s4 walk1 与 walk2 均 PASS，playing）、449 用量仍未验证（walk1 崩溃在 461 前、walk2 详情段守卫跳过；需轮次完成 + calls>=1）。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 P2(c) 提醒时间按账号时区换算

- **来源**：Wave 3 结转 P2(c)（Wave 3 期末报告 (f)；前端 NOTES ⑫走查教训：后端把无偏移 run_at_local 按账号时区理解，前端表单原样送 datetime-local 值，容器 UTC now+2h 会被判为过去 422）。工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底子批 4 提交 `b78ac5fc`。
- **变更**：`console-src/src/pages/Reminders.tsx`——新增账号时区换算（`GET /v1/a2a/settings` 取 timezone，默认 America/Tijuana）：① 发送：本机墙钟 → 瞬时 → 账号时区墙钟字符串再发 `run_at_local`，后端按账号时区读回同一瞬时；② 显示/剩余：后端回的 `run_at_local`（账号时区墙钟）按账号时区解析成瞬时再算 dueSoon 与剩余（旧 `new Date()` 按本机解析，时区不同即错）；③ 输入框标注“时间（账号时区）”+ 说明行（填本机时钟时间、保存时换算、列表均为账号时区时间）；④ 账号时区未加载成功时退回旧行为（原样发送、本机解析），不回归。换算用 `Intl.DateTimeFormat` 取时区偏移（两遍 DST 修正），无新依赖；Reminders.tsx 不在 i18n 核心扫描范围，无 DICT 改动。后端无改动（`create_explicit` / `describe` 的账号时区语义为 F14 既定行为）。
- **签章**：随变更重签（65 文件，指纹 `1e5499456070593766548323a136258575413b51a36ac4bb94bfbb77908bdb59`，原子批 4 `39fa157dc8f2bab9e4df6b8770f87e492d0dd1fc6494884b9fe40e24ebc47e67`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-11T01:05:23Z）。文件数 65 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-p2c.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass；换算数学 node 抽查 5 组全对（上海 10:00→UTC 02:00、洛杉矶冬 10:00→UTC 18:00/夏 10:00→UTC 17:00、往返精确、午夜边界）；端到端探针（`w4-p2c-probe.log`，rc=0）6/6 PASS：账号时区 Asia/Shanghai、创建成功、API `run_at` 与填入瞬时差 0.3 分钟、`run_at_local` 为上海墙钟（`11:12:00+08:00`）、截止提醒剩余“1 小时 59 分”、零 pageerror。探针第 1 跑曾因路由大小写（`#/p/reminders` 应为 `#/p/Reminders`）与剩余断言误取“24 小时”标题文案而失败，均为探针脚本问题，已修后通过。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 P2(d) 离席锁解锁回工作台

- **来源**：Wave 3 结转 P2(d)（Wave 3 期末报告 (f)：离席锁解锁只去遮罩、不一定回工作台）。工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底 P2(c) 提交 `8a5ebb02`。
- **变更**：`console-src/src/App.tsx`——`IdleLock` 的 `onUnlocked` 由只 `setLocked(false)` 改为同时回工作台（`location.hash="#/p/workbench"` + `setPage("workbench")`；hash 已是工作台时只 `setPage`，不重复触发；不 `reload`，不丢进行中的事，与锁屏“解锁不会丢掉正在做的事情”一致）。后端无改动。
- **签章**：随变更重签（65 文件，指纹 `d7a9984283afe61d97e1e48aa11cfb5c3767250d0529d12d3e54239f184d92ce`，原 P2(c) `1e5499456070593766548323a136258575413b51a36ac4bb94bfbb77908bdb59`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-11T01:14:53Z）。文件数 65 不变。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-p2d.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass；端到端探针（`w4-p2d-probe.log`，rc=0）6/6 PASS：锁前在 `#/p/Reminders`、API 锁屏 200、锁屏出现、解锁后锁屏消失、hash 回 `#/p/workbench`、工作台已渲染，零 pageerror。

### 2026-12-10 · FULLMARKS Step2 Wave 4 B 线 P2(e)① EN 浮钮经典态遮挡右栏页签

- **来源**：Wave 3 结转 P2(e)①（Wave 3 期末报告 (f)；前端 NOTES ⑦①：经典态右上角 fixed 的 EN 开关盖住右栏顶栏第三个页签右缘，显示为「未来…」；W2 经典截图 `w2-r1-desktop-bots-created.png` 同症；根因：R5 Fix-C 的 `right:340px` 左移只在未来态 `body.jf-on` 生效，经典态未覆盖）。工作克隆 `YHD-s3-step2-wave4-e5`，分支 `jarvis-w4-e5`，基底 P2(d) 提交 `e903feb7`。
- **变更**：`console/theme/jarvis-i18n.js`——R5 Fix-C 规则去 `jf-on` 限定（`body.jf-on:has(.wb-shell)` → `body:has(.wb-shell)`），`right:340px` 两态同治；登录页与子页面（无 `.wb-shell`）保持右上角不动。后端无改动。自纠：首版重建曾因注释提前闭合 `*/` 致整脚本 `SyntaxError: Unexpected number`（探针 `sw null` + 2 pageerror 抓获，未提交），已订正并 `node --check` 通过后重建；教训：改主题 JS 后须 `node --check`（tsc/npm 不覆盖主题资产）。P2(e)②（未来舞台吉祥物与聊天卡重叠）未做：修法须选新宽度（缩聊天列 / 移舞台 / 缩 HUD），属布局裁定，Wave 3 已记“留待协调员裁定”，本轮只实测记录、不自行定宽。
- **签章**：随变更重签（65 文件，指纹 `39ca00fb6a8eaf79585d74819d23cb5f4f9ecfc4398c6b8c923d2317b402f31b`，原 P2(d) `d7a9984283afe61d97e1e48aa11cfb5c3767250d0529d12d3e54239f184d92ce`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-11T01:44:31Z）。文件数 65 不变。注：首版重建指纹 `15a828bbf938f3d943f3e4a67a5c551cf4cd15d9326547ecadc15a4feea78ec2` 为带破损注释版，已作废、未提交。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-p2e.log`，742 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass、dist `node --check` 通过；端到端探针（`w4-p2e5-probe-postfix.log`，rc=0）：修前实测经典态交叠 `#jf-switch` 988px²、经典钮 725px²、未来钮 175px²（`w4-p2e5-probe.log`，首载无重载路径，Bot 选中后 `#jf-tabs` 在位）；修后开关移至 x1062（`right:340px`）、六项交叠全 0、零 pageerror，截图 `p2e5-classic-bot.png` 目检数据/我的空间/未来/经典四钮全露。P2(e)②仍重叠待裁定：未来态吉祥物框 562–906 与聊天卡 317–619 交叠 24339px²（与 `.wb-main` 35014px²），见 `p2e2-future.png`。

### 2026-12-11 · FULLMARKS Step2 Wave 4 B 线合线统一重建（rebase 到已合线树 A+C+D 后重建重签）

- **来源**：B 线合线准备（主线直接派发）：e5 分支 `jarvis-w4-e5`（HEAD `5d2d4f07`）rebase 到整合分支 HEAD `ed5be7ec`（A 线 P1 + C 线 + D 线已合线），重放七提交为 `ab22df69`、`300508df`、`b52a4a78`、`5e967ae9`、`0785355e`、`f3b3b777`、`6c340546`；冲突全为哈希 dist 资产 + contract/index/CANON/tsbuildinfo，按铁律处理（资产丢弃、CANON 双条目保留）；与 e5 尖源码差只剩 C 线增量，B 线零丢失。
- **变更**：源码零改动（纯合线重建）；dist 统一重建重签：65→67 文件（C 线新增 Members/MembersPermissions/SharedThreads 等资产并入），sw.js 预缓存清单刷新为本次构建真实产物（VERSION=W4-20261211，40 资产）。
- **签章**：随合线重签（67 文件，指纹 `7dc60f6abe3f66ca6f5f82c9a26645e854251c6af85e3eabee54b1ed1a5f14b4`，原 B 线 `39ca00fb6a8eaf79585d74819d23cb5f4f9ecfc4398c6b8c923d2317b402f31b`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`（2026-12-11T01:57:10Z）。
- **验证**：护栏 5/5、OpenAPI 验证（见 `w4-frontend-openapi-w4-e5-merge.log`，751 paths 0 幽灵/0 缺失）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass、后端目标测试 13 文件 68 passed、规范 smoke（`scripts/smoke_release_ui.py`，8951）3 屏零 pageerror PASS。待复核项补验：s3 走查 95/4（466–475 得 19/20，唯一 FAIL 467 为走查伪影已定根因）；s4 走查 100/3 后崩溃于 481 入口，481–500 三次尾部探针均被环境堵住（配额 Errno 122 瞬时超限致网关起不来，10MB 写探针失败），未验证、本轮未合线，见 JOURNAL §二十二–§二十五。

### 2026-12-10 · FULLMARKS Step2 Wave 3 B 线收口重建 · P1-1 + E4 + i18n 补齐 + 主题对比度修复

- **来源**：Wave 3 B 线（工作克隆 `YHD-s3-step2-wave3-frontend`，分支 `jarvis-w3-frontend`，rebase 到 Wave 3 整合线 `78d77731` 后的收口重建；主线独立复核发现 i18n 集成缺口与未来主题对比度 2 对不达标，主线补齐后统一重建重签）。
- **变更**：① i18n：`console/theme/jarvis-i18n.js` DICT +163 条（App/Workbench/Approvals/Settings/MyData 的 B 线 E4 新串）、PATTERNS +12 条（最近消息行/交接标题/图片标注/合并来源/交接完成/合并完成/语音识别失败/决定时间/委托完成/批量完成/批量拒绝缺原因/决定人）、`scripts/i18n_coverage.py` DYNAMIC_PATTERNS +12 条；覆盖检查静态缺失 166→0、动态缺失 12→0、未验证动态 0。② 主题对比度：`console/theme/jarvis-future-theme.css` `--os-on-accent` #FFFFFF→#1A1A1A（白字 on #E8821E 仅 2.75）、`--os-accent-text` #B25E10→#A8540D（on #F5F5F5 由 4.28→4.89，与 E13 tokens.css 同值）；对比度 27 对全部达标。③ 经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物。
- **签章**：随变更重签（64 文件，指纹 `2eaf65b4591d02c2…`，原 A+C `e4afbedc…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。
- **验证**：护栏 5/5、OpenAPI 验证（742 paths，0 ghosts / 0 missing）、i18n 覆盖 0/0/0、对比度 27/27、tsc --noEmit 0 错、npm test 6 pass、后端相关测试 23 passed（presave/乐观保存/记忆层/聊天网关）。

### 2026-12-10 · FULLMARKS Step2 Wave 3 主线合线重建 · A 线 + C 线统一重建重签

- **来源**：Wave 3 主线合线（A 线 `jarvis-w3-carry` 已合线 + C 线 `jarvis-w3-e11e14` 87f95c87 merge commit 合线；两线 dist 哈希资产 rename/rename 冲突 101 件，按中段盘点口径合源文件后统一重建重签，旧哈希资产作废）。
- **变更**：`console-src/` 合并态重建（A 线 presave 发送路径 + C 线 Memory 页/无障碍/i18n/主题层），经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js VERSION 由构建注入。
- **签章**：随变更重签（63 文件，指纹 `e4afbedc1a2b6252…`，原 A 线 `f38fb0f6…` / C 线 `7d364e95…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 63（A 线 62 + C 线新增 Memory chunk）。
- **验证**：护栏 5/5、OpenAPI 验证（742 paths，0 ghosts / 0 missing）、A 线 + C 线新测试与回归合计 74 passed。

### 2026-12-09 · FULLMARKS Step2 Wave 3 A 线 · P1(b) 发送时即时保存（W2M-1）

- **来源**：Wave 3 A 线（工作克隆 `YHD-s3-step2-wave3-carry`，分支 `jarvis-w3-carry`，基底 Wave 2 合线尖 `3b8aa6a1`）；Wave 2 唯一 FAIL（发 A 消息后 1 秒即刷新、重启后 A 的聊天记录不在）的修复。
- **变更**：仅 `console-src/src/pages/Workbench.tsx` 发送路径最小范围——`sendNow` 在导航检查之前先调轻量 `POST /v1/chat/presave` 落 user turn（状态 pending，`client_request_id` 幂等键同传给流式请求；presave 遇 503 重试一次、10 秒超时；失败不阻塞流式发送，流内仍有 P0-2 乐观保存兜底）；导航指令走通时调 `POST /v1/chat/presave/retract` 撤回 pending 行，历史里不留孤儿消息。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物 + VERSION bump 为 `W3-20261209`。后端变更（不在本节登记范围）：`src/gateway/chat.py`（presave/retract 两端点 + 流式认领）、`src/ai/conversation_store.py`（`client_request_id` 列 + presave/认领/撤回/状态翻转）、`src/ai/jarvis.py`（`adopt_presaved_turn` + `_commit_turn` 翻 user 行状态）、`src/gateway/rate_limiter.py`（两端点进 `PROBE_EXEMPT_PATHS`，只豁免慢速身份校验、JWT 认证不变），见执行记录。
- **签章**：随变更重签（62 文件，指纹 `f38fb0f6b843028cb99357143cfb0e716a73f35da4371d207daaebf3d8af5a5f`，原 `c836a6114db4036e69569332e95f21b84499d55557ca20c733cd50aafc937103`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 62 不变（35 个 assets 全量换哈希名，内容除 Workbench 分块外逐字一致；theme 目录逐字相同）。
- **验证**：护栏 5/5、OpenAPI 验证（733 → 735 paths，0 ghosts / 0 missing）、tsc、npm test、FAIL 场景复现脚本修复前 FAIL（`w3-presave-repro-pre.log`）→ 修复后 PASS（`w3-presave-repro-post.log`，含库内直查）。
### 2026-12-10 · FULLMARKS Step2 Wave 3 C 线 · E14 记忆页 + 删除入口（E6 三项 UI + E11 删除 UI）

- **来源**：Wave 3 C 线 E14 UI（工作克隆 `YHD-s3-step2-wave3-e11e14`，分支 `jarvis-w3-e11e14`，基底 Wave 2 合线尖 `3b8aa6a1`）；验收：记忆时间线/导出/遗忘可用、删除预览可用、EN 两页零中文残留、pytest 全过。
- **变更**：`console-src/src/pages/Memory.tsx` 新建（记忆页：分层计数 + 决定规则 + 时间线搜索 + 导出 JSON/Markdown + 单条遗忘两步确认；`registry.ts` 注册）；`console-src/src/pages/MyData.tsx` 加 `DeleteMyData` 区（先 dry_run 预览删除范围，再显式确认执行 `POST /v1/accounts/delete-my-data`，文案写明保留项）；`console/theme/jarvis-i18n.js` 本波共加 DICT 43 条、PATTERNS 4 条、FRAGMENTS 2 条（含后端分层名与导出清单文案；种子中文内容属用户数据，不翻译）。
- **签章**：随变更重签（63 文件，指纹 `7d364e9531455076565c4b481f0b3b84972dd8e90df0c06e2897ac427a3eebc7`，原 `9967f9a5…`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 62 → 63（新增 Memory chunk）。注：中途重签三次（首签 `03acd734…`，补后端分层名重签为 `edac88ef…`，补“· 命中”碎片漏逗号致检查失败、构建被 `;` 链带跑，已作废重建为 `5651c582…`，补导出清单重签为本指纹），护栏每次 5/5 通过。
- **验证**：护栏 5/5；`scripts/i18n_coverage.py` exit 0（13 文件）；`scripts/e14_memory_check.py` PASS（时间线 + 决定规则 + 分层计数、导出 JSON 含种子文本、遗忘两步确认后消失、删除预览对话框、EN 两页 CJK=0，见 `FULLMARKS-w3-e14-*`）；`tests/test_i18n_coverage.py` 通过。

### 2026-12-10 · FULLMARKS Step2 Wave 3 C 线 · E13 无障碍（跳到主内容 / 焦点可见 / 对比度修）

- **来源**：Wave 3 C 线 E13（工作克隆 `YHD-s3-step2-wave3-e11e14`，分支 `jarvis-w3-e11e14`，基底 Wave 2 合线尖 `3b8aa6a1`）；验收：键盘走通三类（R6-000091/92/93 走法）、对比度检查通过、pytest 全过。不改视觉设计，只补可达性。
- **变更**：`console-src/src/App.tsx` 加跳到主内容链接（复用 DICT 已有“跳到主内容”）+ `<main id="wb-main">` 地标；`console-src/src/styles.css` 加全局 `:focus-visible` 描边（键盘触发才显示）与跳到主内容链接样式，并把两处浅色硬编码改成主题变量（`nav a` 与 `.wb-empty` 走 `var(--os-text-dim)`，亮色回退保持原观感）；`console-src/src/styles/tokens.css` 强调文字色 `#B25E10`→`#A8540D`（浅灰卡上 4.28→4.89）；`console/theme/jarvis-theme.css` 三处 `#8d7861`（消息时间、作曲家脚注、空态）改走 `var(--os-text-dim)`（底色上 4.48→10.10）；`console-src/src/pages/Workbench.tsx` 聊天记录加 `aria-live="polite"` 与 `aria-label="聊天记录"`（DICT 补“聊天记录”）。审批卡决定按钮本就是原生 `<button>`，键盘可达由走查实测。
- **签章**：随变更重签（62 文件，指纹 `9967f9a57009e087ec843daa1b838f76c5d74b44dcc5bf430e2ee36de44ca5bf`，原 `25310e6e6b5ab95f370cef927a4d26d8e5f38b4c73c6002104e71b26b31ae474`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 62 → 62（只换 chunk 哈希名与主题/样式资产内容）。
- **验证**：护栏 5/5；`scripts/a11y_contrast.py` exit 0（27 对全部达标）；`scripts/e13_keyboard_walk.py` PASS（R6-000091 跳到主内容 + 35 个 Tab 停点全程描边可见 + 键盘发送 + Tab 进审批中心 + 种卡后 Tab 到“仅这一次”键盘决定；R6-000092 200% 放大四页无横向溢出；R6-000093 强制颜色四页正常渲染、焦点描边可见；实测计算样式对比度四页零失败，见 `FULLMARKS-w3-e13-*`）；`tests/test_a11y_contrast.py` 通过。

### 2026-12-10 · FULLMARKS Step2 Wave 3 C 线 · E12 国际化（语言覆盖 + 设置语言开关）

- **来源**：Wave 3 C 线 E12（工作克隆 `YHD-s3-step2-wave3-e11e14`，分支 `jarvis-w3-e11e14`，基底 Wave 2 合线尖 `3b8aa6a1`）；验收：覆盖检查脚本 exit 0、EN 模式核心页面无中文残留（品牌名 Jarvis 除外）、Playwright 双语截图。
- **变更**：`console-src/src/pages/Settings.tsx` 加语言切换区（E4 打磨点 397，`#settings-language`，中文/English 两按钮，调叠加层 `window.__jarvisSetLang`，与浮钮共用 `jarvis.lang.v1` 键）；`console/theme/jarvis-i18n.js`（主题层逐字复制进 dist）本波共加 DICT 340 条（核心页面静态文案 302 + 后端渲染串 35 + 空列表前缀 3）、PATTERNS 25 条（模板/JSX 拆分复合串 19 + 后端复合串与后缀全形 6）、FRAGMENTS 31 条（JSX 拆分节点碎片 29 + 后端计数碎片 2）、`window.__jarvisSetLang(lang)` 编程切换；E12 改动 F3 口径：EN 模式下 `贾维斯` 译为 `Jarvis`（DICT 键），`鎏灏環球` 保持原样（核心页面无出现）。`openapi.yaml` 同步补 7 条本波已合线路由（E11 `/v1/accounts/delete-my-data` 1 条 + E14 `/v1/memory/*` 6 条，纯增无删，见 `--write` 再生）。
- **签章**：随变更重签（62 文件，指纹 `25310e6e6b5ab95f370cef927a4d26d8e5f38b4c73c6002104e71b26b31ae474`，原 `c836a6114db4036e69569332e95f21b84499d55557ca20c733cd50aafc937103`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 62 → 62（只换 chunk 哈希名与 i18n 资产内容）。注：中途重签三次（首签 `0fc46644b143…` 后补 21 条 FRAGMENTS 重签为 `5e1b26044a67…`，补空列表前缀 3 条重签为 `5ace8f69…`，补后端渲染串 35 条重签为本指纹），护栏每次 5/5 通过。
- **验证**：护栏 5/5、OpenAPI 验证 PASS（740 路径）、`scripts/i18n_coverage.py` exit 0（静态 0 · 动态 0 · 未验证 0）、`tests/test_i18n_coverage.py` 通过、Playwright 双语验证 `scripts/e12_bilingual_check.py` 通过（ZH/EN 各 5 页截图，EN 零中文残留，见 `FULLMARKS-w3-e12-*`）。
### 2026-12-10 · FULLMARKS Step2 Wave 3 前端线（B 线）· P1-1 单浅色主题颜色合并

- **来源**：Wave 3 前端执行线（工作克隆 `YHD-s3-step2-wave3-frontend`，分支 `jarvis-w3-frontend`，基底 Wave 2 合线尖 `3b8aa6a1`）；Wave 2 期末报告 P1-1 延期说明（Wave 2 只落地结构，颜色合并延期，默认主题仍为深色经典）。
- **变更**：只改颜色，不改布局/可见性/层叠。经典/未来双主题覆盖层的 `!important` 颜色规则合并为单套浅色主题（tokens.css 调色板：底 #FFFFFF、卡 #F5F5F5、墨 #1A1A1A、次墨 #5C5C5C、线 #E5E5E5、主橘 #E8821E、冰川蓝 #7FB8D8、危险 #B3261E）：`console/theme/jarvis-theme.css` 72 条与 `jarvis-future-theme.css` 91 条颜色规则逐条替换；`console-src/src/styles.css` 两套变量块统一为浅色 token、硬编码深色值替换；`console-src/index.html` theme-color → #FFFFFF、color-scheme → light；未来主题 JS 亮度期望值 → #FFFFFF、舞台吉祥物由深色小铁 holo 图换为吉祥物 B 原图（`/jarvis-soft-companion.png`，登录 mark 与移动品牌亦同步）、舞台底改浅色、遮罩规则删除；经典主题 JS 广播条与按钮改浅色。语义琥珀/绿保留语义、为浅底加深；深色残留仅有意保留项（遮罩 scrim、琥珀徽章、说话态高亮）。主题切换按钮保留（两态现为同套浅色下的两种布局，非深/浅切换）。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新为本次构建真实产物 + VERSION bump 为 `W3-20261210`。
- **签章**：随变更重签（62 文件，指纹 `73d3cdb71c39d66e9dde772ee1ceb6df7bd5a8125ea37f18162659807fdb9b70`，原 `c836a6114db4036e69569332e95f21b84499d55557ca20c733cd50aafc937103`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T01:46:24Z）。文件数 62 不变；35 个 assets 全量换哈希名（内容除颜色与导入哈希外一致）。注：首签指纹 `d58fb328…`（2026-12-10T01:08:34Z）后，走查发现舞台吉祥物 B 源图为不透明浅灰底矩形（非透明 PNG），原“无需遮罩”判断有误、舞台露灰底矩形，补径向遮罩渐隐四角后重签为本指纹（见 NOTES 剩余问题 ①）。
- **验证**：护栏 5/5、OpenAPI 验证 PASS（733 paths，0 ghosts，0 missing）；Playwright 桌面 3 轮 + 移动 390px 真测（建号、经典/未来双态、新建 Bot 三态可见、建 Bot、发消息、零 pageerror；改前深色截图 01-future/02-classic 与改后浅色截图逐项对照，见 NOTES 与 `w3-frontend-*` 日志）。

### 2026-12-10 · FULLMARKS Step2 Wave 3 前端线（B 线）· E4 子批 1（331–352）

- **来源**：Wave 3 前端执行线（工作克隆 `YHD-s3-step2-wave3-frontend`，分支 `jarvis-w3-frontend`，基底 Wave 2 合线尖 `3b8aa6a1`）；先行计划 E4 节 + 路线图第十二批 331–400。
- **变更**：新增 `console-src/src/lib/e4store.ts`（本机持久，localStorage，键前缀 `jarvis.e4.v1`，凡本机项 UI 均标“仅本机”）；`console-src/src/pages/Workbench.tsx` + `console-src/src/styles.css`：331 侧栏折叠（≥721px 时宽 64px 只留图标）、334 最近使用、335 面包屑、336 全屏（Esc 退出）、337 迷你模式、338 多标签页、339 画像页、340 Bot 备注、341 合并、342 归档 + 已归档区恢复、343 状态灯、344 交接、345 模板、346 权限链入、347 引用、348 对话内搜索、349 置顶对话、350 草稿自动保存、351/352 未接入诚实标注（撤回禁用 + “已读：未接入”）。332 置顶、333 分组已有，仅验证。修复两处：① recoverInflight（P0-2 在途恢复）会冲掉 E4 草稿——已有草稿时不覆盖，并按包含关系认同条（服务端落库正文去引用块，免重复补 user 消息）；② 合并弹窗以 `sel`（派生自可见列表）为渲染条件，合并归档 `sel` 后列表刷新致弹窗卸载、回执永不显示——改取开弹窗时快照的 `mergeSel`。另合并加 45 秒单次超时 + 瞬时失败重试 + POST 落库核对防重复建（网关高负载下 503/响应丢失）。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新 + VERSION bump。
- **签章**：随变更重签（62 文件，指纹 `dc0ef0ba84eb9dd4bfd3a95ea654f1741f9acc3f5e81840b72cffc7e9405b0d8`，原 `73d3cdb71c39d66e9dde772ee1ceb6df7bd5a8125ea37f18162659807fdb9b70`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T03:50:04Z）。文件数 62 不变。注：中间签章 `e4s1 9ac7f850…`、`e4s1fix 247e232f…`、`e4s1fix2 41b0a203…`、`e4s1fix3 17b0abb c…`、`e4s1fix4 3b739b01…` 均为本子批调试过程签章，最终为本指纹。
- **验证**：护栏 5/5、OpenAPI 验证 PASS（733 paths，0 ghosts，0 missing）；Playwright E4 s1 走查 49 项断言 + 零 pageerror 全过（run10，RESULT: PASS；日志 `w3-frontend-e4s1-playwright10.log`；截图 `w3-frontend-shots/e4s1-*.png`：collapsed/tabs/fullscreen/mini/profile/merge-done）。

### 2026-12-10 · FULLMARKS Step2 Wave 3 前端线（B 线）· E4 子批 2（353–374）

- **来源**：Wave 3 前端执行线（工作克隆 `YHD-s3-step2-wave3-frontend`，分支 `jarvis-w3-frontend`，基底 Wave 2 合线尖 `3b8aa6a1`）；先行计划 E4 节 + 路线图第十二批 331–400。
- **变更**：`console-src/src/pages/Workbench.tsx` + `console-src/src/lib/e4store.ts`：353 语音输入（MediaRecorder → FormData POST /v1/voice/transcribe，文字填回输入框）、354 图片标注（点图放标注点，标注文字随消息发出，点位仅本机 e4store）。`Approvals.tsx` 重写：355 历史 tab（待批/全部/已批准/已拒绝/已过期）、356 原因（拒绝必填 + 历史列显示）、357 批量（多选 + 批量批准/拒绝，成功提示延时 6 秒后刷新）、358 委托（POST /v1/a2b/delegate）、359 过期列表、360 高风险标红（可撤性/类型）。`Routines.tsx`：361 月视图日历（next_run_at 落 ⏰ 格 + /v1/calendar/events 落 📅 格）、362 运行日志、363 全部暂停/恢复（pause-all）、364 复制、365 失败提醒横幅 + 失败任务列表。`CapabilityCenter.tsx`：366 技能详情弹窗（列表行 + 审计 + 文件拼装，明示无 GET 详情端点）、367 启用/停用、370 推荐技能（本机启发式已标注）。`Knowledge.tsx`：368 异步上传（POST /v1/knowledge/documents/upload/jobs 202 + 任务号，本机任务列表可刷新状态）、369 知识更新提醒（GET /v1/knowledge/enterprise/expiring）；另修预存 404：企业块由 `GET /v1/knowledge/enterprise`（裸路径无此路由）改 `/enterprise/status`。新页 `Computers.tsx` + 注册：371 电脑截图（会话列表/创建/截图 actions kind=screenshot/审计/关闭；截图仅回 sha256/bytes，无实时画面）、374 电脑重启（无 restart/reboot 端点，禁用按钮 + 标题说明常驻可见）。`Files.tsx` 重写：372 文件浏览（面包屑 + 进入/下载）、373 文件直传（POST /v1/files/upload）。`styles.css` 新增 `.wb-approval-highrisk`、`.wb-cal-*`、`.wb-annot-*`（舞台 min-height 240px 防图片未加载塌陷）、`.wb-card-selected`。修复五处：① routines 读 `r.next_run`，后端字段实为 `next_run_at`——日历无项；② 批量成功提示被立即 reload 冲掉——延时 6 秒后刷新（三处同改）；③ 标注舞台图未加载高度塌陷点不到——min-height 240px + 浅灰底占位；④ 知识企业块预存 404——改 /enterprise/status；⑤ 电脑建会话拒绝文案读不到（`api()` 丢弃错误 detail）——建会话走本地 fetch 读 detail.code/message，whitelist_denied 译中文、其余有 detail 的原样展示。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新 + VERSION bump。
- **签章**：随变更重签（64 文件，指纹 `a4c23000bed884516e46f093dd404954a8b9c46244f983b63f2e0a9410096e59`，原 `dc0ef0ba84eb9dd4bfd3a95ea654f1741f9acc3f5e81840b72cffc7e9405b0d8`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T09:16:54Z）。文件数 62→64（新增电脑页 Computers.tsx 及其 chunk）。注：中间签章 `e4s2 aeca098d…`、`e4s2fix 1e80c66a…`、`e4s2fix2 2e0bd481…`、`e4s2fix3 427e37d7…`、`e4s2fix4 bd164ed9…`、`e4s2fix5 da177635…`、`e4s2fix6 5195069a…`、`e4s2fix7 7014a972…` 均为本子批调试过程签章，最终为本指纹。
- **验证**：护栏 5/5、OpenAPI 验证 PASS（733 paths，0 ghosts，0 missing）；Playwright E4 s2 走查 36 项断言 34 PASS + 零 pageerror（run18；日志 `w3-frontend-e4s2-playwright18.log`；截图 `w3-frontend-shots/e4s2-*.png`：approvals/routines-cal/skills/computers/files）。未过 2 项均为环境限制：353 转写回文（接线已证 POST 已达后端；首用 small 模型约 466MB 自 HF 下载，沙箱 CDN 极慢致 180 秒内无回文）、354 标注图加载（标注流程本身全过，唯 /v1/files/download 取图在重载网关下 60 秒内未完成）。三档：真实实现 20 项、模拟功能 1 项（370）、未接入 1 项（374）。另：371 活体截图回执待 B3 白名单数据面接入后复测（本树 deny_all_whitelist，建会话恒 403 whitelist_denied，curl 与 UI 双路实测）；走查中另定位后端 token 二次刷新丢 kind=human 缺陷（见 NOTES 剩余问题 ⑥，属后端/鉴权线）。

### 2026-12-10 · FULLMARKS Step2 Wave 3 前端线（B 线）· E4 子批 3（375–379 + 383–396 + 398–400）

- **来源**：Wave 3 前端执行线（工作克隆 `YHD-s3-step2-wave3-frontend`，分支 `jarvis-w3-frontend`，基底 Wave 2 合线尖 `3b8aa6a1`）；先行计划 E4 节 + 路线图第十二批 331–400。
- **变更**：`console-src/src/pages/Workbench.tsx`：386 接力（最近 10 条对话摘要经 /v1/chat/stream 发给目标 Bot，回执以 POST 被接受为准、不等整条流）、387 @点名（输入 @ 出 Bot 选择器，点选切会话，仅本机）、388 会议模式（免打扰开关，仅本机）、394 敏感信息打码（显示层正则掩码 Key/手机号/卡号，开关在设置页）、398 欢迎语（画像页按 Bot 设欢迎语，无历史时首条展示，仅本机）、399 离线提示（navigator.onLine + 每 30 秒探 /v1/ready，离线横幅）、400 自动重连（chat/stream 网络异常时 3 次退避重试 + 重连提示）。`App.tsx` + `Settings.tsx`：396 字号（标准/大/特大，body 类全站生效）、395 夜间模式定时（到点亮度滤镜变暗，非第二套颜色主题；60 秒复核 + 设置改后即时生效事件）、394 打码开关、`Settings.tsx` 显示与护眼区。`Usage.tsx`：376 预算提醒（GET/PUT /v1/ops/balance-alerts + 本机月度阈值）、377 月度账单（days=30 汇总块）、378 省钱建议（按 by_model 未知价/高花费启发式，已标注仅供参考）、379 成本上限锁死（POST /v1/a2a/usage/caps + GET /v1/a3s/usage/cap-policy + 本机锁死标记）。`Notifications.tsx` 重写：383 通知分级（done/stuck/needs_decision 三类筛选 + 级别开关 + 确认）、389 手机通知（控制台内通知记录 + 免打扰时段，真推送属 W12 不做）。`Reminders.tsx` 重写：384 每日待办（创建/列表/删除）、385 截止提醒（24 小时内到期按时排序 + 剩余时间）。`Computers.tsx`：375 多电脑（GET /v1/lan-access/devices 列表）。`MyAccountSecurity.tsx`：390 扫码登录（无端点，禁用按钮 + 常驻说明）、391 登录提醒（GET /v1/audit/events?action=login）。`MyData.tsx`：392 数据导出（POST /v1/accounts/export/all ZIP 下载 + POST /v1/chat/export；旧 Actions 的 GET 标注已改 POST）。393 锁定为既有实现（IdleLockSection 立即锁定钮），本子批只验证。`styles.css` 新增 `.wb-mention-picker`、`.wb-offline-banner`、`.wb-relay-panel`、`body.wb-font-lg/xl`、`body.wb-night-dim`。修复一处：386 接力回执原等整条流回完，重载网关下 240 秒等不到（摘要其实已落库）——改 r.ok 即出回执。经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）；sw.js 预缓存清单刷新 + VERSION bump。
- **签章**：随变更重签（63 文件，指纹 `41a902ee7ad903b4802d6b5f91bcd8c5449a9a28dd6d123d2931b222c03cc340`，原 `a4c23000bed884516e46f093dd404954a8b9c46244f983b63f2e0a9410096e59`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/`built_at`（2026-12-10T10:13:32Z）。文件数 64→63（本次构建 chunk 合并）。注：中间签章 `e4s3 e12c7d74…`（2026-12-10T09:43:22Z）为本子批首签，最终为本指纹。
- **验证**：护栏 5/5、OpenAPI 验证 PASS（733 paths，0 ghosts，0 missing）；Playwright E4 s3 走查 44 项断言 + 零 pageerror 全过（run6，RESULT: PASS；日志 `w3-frontend-e4s3-playwright.log`；截图 `w3-frontend-shots/e4s3-*.png`：workbench/settings/usage/notifications/reminders/computers/security/mydata）。三档：真实实现 13 项、模拟功能 8 项（均标仅本机/启发式）、未接入 1 项（390）。走查六轮始过：run1 撞 aria-label 定位错（接力/会议按钮）+ run2 386 等流超时与 mention 选择器撞契约占位 + run3/run4 400 双拦截致网关三倍流生成、398/393 等待不足、393 解锁断言错 + run4 首跑被运行时 SIGTERM 中断 + run5 384 时区错（UTC 时间被判过去）与 383 确认等不足（见 NOTES s3 验证结果节）。

### 2026-12-09 · FULLMARKS Step2 Wave 2 前端线 · P0/P1/P2/E7 + 422 修 + 吉祥物 B 落地

- **来源**：Wave 2 前端执行线（工作克隆 `YHD-s3-step2-wave2-frontend`，分支 `jarvis-step2-wave2-frontend`，基底 Wave 1 已合线 `1c69b6ab`）；审查附录 1 P0/P1/P2 清单 + Hughes 2026-12-09 12:39 P0 验收细节。
- **变更**：`console-src/` 重建 + 主题层修订，经 `console-src/scripts/stage.mjs` 重建 + rsync promote（排除 console-contract.json）。P0-1：经典主题删隐藏 rail-top/Bot 列表两规则，右键菜单“新建 Bot”改为真触发原生创建，未来主题 ≥1100px rail 改左侧玻璃面板（主面板右移至 left:292px，状态条同步右移）；P0-3：详情面板加改名（行内编辑）+ 删除（二次确认弹窗），并删经典主题整栏隐藏 `.wb-right` 的规则（否则改名/删除入口在默认主题下不可见）；P1-10/P2-6：删经典主题整栏隐藏 `.wb-chat-head` 的规则（重做后的头栏装着审批中心入口、详情开关、搜索记录、导出记录与移动端汉堡按钮，旧“重复欢迎头”注释已失效）；P0-4：顶栏汉堡按钮 + 移动端抽屉侧栏；P1-1：两栏工作台结构、胶囊输入框、审批/数据收进右上角抽屉、设计 token 文件（`src/styles/tokens.css`），单浅色主题颜色合并延期（见 NOTES）；P1-2：会话按 Bot 独立（`workbench-<bot_id>`）；P1-3：创建弹窗名称/角色必填 + 新建分组；P1-4：输入框模型/Agent 快捷选择；P1-5：吉祥物 B 蛋形小伙伴原图裁切落地（工作台左上、Bot 头像、空状态、favicon、App 图标），删旧标志残留（`favicon.svg` 方舟反应堆、`xiaotie*.webp` 小铁机器人）；P1-6：默认中文；P1-7：搜索框前端过滤（后端 q 参数未合线，已注明）；P1-8：聊天附件上传；P1-9：设置聚合总览；P1-10/E7：审批抽屉化（含移动审批与进度）；P2-1：等待进度 + 去配 Key 入口；P2-6：快捷键 + 记录搜索/导出；Settings 唤醒 422 修（监听先读状态发 `{enabled}`，检查改文件上传）；ACTS 7 项 422 修（行内小表单补必填字段）；登录 client 接 `detectClient()`；sw.js 预缓存清单刷新为本次构建真实产物（旧清单引用的哈希文件已不存在）+ VERSION  bump 为 `W2-20261209`。2026-12-09 22:2x 续修两项：① P0-4 移动端层叠缺陷——390px 下 rail 抽屉打开时“新建 Bot”弹窗提交按钮被抽屉拦截点不到（根因：`.wb-dialog-backdrop` z-50 低于移动端 rail 抽屉 z-60、经典主题移动端 rail z-1200 !important、未来主题移动端 `.wb-right` 覆盖层 z-1150、审批抽屉 z-60），将弹窗 backdrop z-index 提至 1300（高于全部抽屉/覆盖层；离席锁屏 z-1000 本就低于经典 rail，属既有主题层叠不一致，本改动不引入）；② P1-6 时区默认值兜底缺口——`Intl.supportedValuesOf("timeZone")` 列表不含 `UTC`/`Etc/UTC`，设备时区为 UTC 时受控 select 无匹配项、浏览器静默显示首项 `Africa/Abidjan`，改为设备时区不在列表中时将其前置进列表。2026-12-09 22:5x 再修一项：③ P0-4 移动端详情盖头缺陷——390px 下选 Bot 后详情自动打开为 fixed 全高覆盖层（top:0），盖住聊天头，实测汉堡中心点（94,67）被详情内注入的 #jf-tabs 行（71,0,319×70）拦截，选后无法再开抽屉切 Bot；根因是 selectBot 无条件 setDetailOpen(true) 与窄屏覆盖层叠加。改为窄屏（<=720px）选 Bot 不自动开详情（聊天优先，详情按需点“查看详情”开；>=721px 侧栏式详情保持自动开），与 styles.css 窄屏覆盖层断点一致。
- **签章**：随变更重签（62 文件，指纹 `6ae64a5bf538204f68ff6522d89bc0e9e85f74bd8c6a80f9d2427a6c6e63ea75`，原 `f454f558700801539843f76fd2773d775989b219b6a041a9d70e2dbc4a5224ae`）；`api_contract=1`、`frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/`built_at`。文件数 64 → 62（删 4 旧标志文件，加 2 吉祥物文件）。注：首签误用裸相对路径键得 `0479b1dd…`，护栏对账发现后已按官方 `console/` 前缀键口径重签；P0-3 补删 `.wb-right` 隐藏规则后重签一次（`2b539bed…`），P1-10 补删 `.wb-chat-head` 隐藏规则后又重签一次（`63bc98db…` → `03c87428…`），语言浮钮 z-index 9999 → 30 后再重签一次（`1e1727ad…`），移动端弹窗层叠修 + 时区兜底修后又重签一次（`fb8c10e2…`），窄屏选 Bot 不自动开详情修后再重签一次（本指纹），护栏每次 5/5 通过。
- **验证**：护栏 5/5、OpenAPI 验证、npm test、tsc、Playwright 双视口真测（见 NOTES 与 `w2-frontend-*` 日志）。

### 2026-12-09 · FULLMARKS Step2-Early E1 §12-3 · 正典 manifest 快捷方式改指 hash 路由 + 重签

- **来源**：主线裁定（2026-12-09）：consoleos §12-3，manifest 三条快捷方式仍是 os
  世代 `?p=` URL，console-src 只读 hash 路由，点开全部落到默认页工作台。
- **变更**：只改 `console/manifest.webmanifest` 三条 shortcut url——总览
  `/?p=enterprise-overview` → `/#/p/Overview`、审批中心 `/?p=approval` →
  `/#/p/approvals`、系统状态 `/?p=status` → `/#/p/SystemDiagnostics`；其余字段、
  icons、start_url、scope、display 均不动；未从 console-src 重建 dist。
- **签章**：随变更重签（64 文件，指纹 `aa6bc9160151bc47323d07d066989b7e7648fce76b55e93e57d739394c6b2170`，
  原 `6fb16df1b71446c39a7a6b0dd2a39f324cb853535626e27f0a6b8e86d31818ff`）；`api_contract=1`、
  `frontend_version=0.6.0-a3` 沿用原值，只刷新指纹/文件数/built_at。
- **验证**：`tests/test_console_single_port.py::TestManifestCannotPointAtAPageThatDoesNotExist`
  2 个 skip 已取消并回归通过；护栏五项全 PASS（见 E1 裁定执行收口笔记）。

### 2026-11-18 · 第二季 V4 · 剔除 26 个 os 世代孤儿 chunk + 签章对账

- **来源**：0.5.0 人工组装时混入的 os 世代重复 chunk（每页一份 wb 正典 + 一份 os
  孤儿），审计报告已盘点（26 个 / 985,822 字节）。
- **变更**：删除 26 个自 `console/index.html` 引用图传递不可达的 assets 文件
  （删除前复核：文件名不出现在 index.html、主题层、manifest、sw.js 任何引用面）；
  `console/assets` 70 → 44 个文件，与 wb 正典 44 可达集一致。
- **签章**：原签章自 2026-11-16 构建后从未刷新（签 54 文件 vs 实际 97，主题叠加层
  与 PWA 资产加入后一直未签），本次按官方算法重签（71 文件，指纹
  `020cd5281bfd930d…`）；`api_contract=1`、`frontend_version=0.4.6` 沿用原值
  （wb bundle 本体未动，不改其出身版本）。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；网关以本 dist
  冷启冒烟三屏零 pageerror（证据 `upgrade2-evidence/shots/v4-smoke-*`，在本仓库外）。

### 2026-11-18 · 第二季 V4 · 主题层补「关于」区下载入口 + 随签

- **来源**：V1.5 遗留项（设置规格卡口径「关于承接下载桌面版」；顶栏下载钮已在
  V1.5 顶栏减肥时移除，入口一直缺位）。
- **变更**：仅 `console/theme/jarvis-theme.js`——新增 `fixAbout()`，在「关于与隐私」
  页常驻一张下载卡（文字链指向与登录页下载链同一地址：仓库 GitHub Releases
  最新版）。dist bundle 本体未动。
- **签章**：随变更重签（71 文件，指纹 `f8009c58108bb67f…`）。
- **验证**：实机渲染验证——卡片可见、链接地址正确（证据
  `upgrade2-evidence/shots/v4-about-download.png`，在本仓库外）；
  `check_frontend_guardrails.py all --strict` 复跑全 PASS。

### 2026-11-21 · 第三季 F2 · 入口去重与黑话清扫（主题叠加层）

- **来源**：万人深走排名 #2（同一视图内重复入口 126 人）+ #33（点
  「贾维斯」进「工作台」名实不符）。逐条销账表在仓库外
  `upgrade3-evidence/f2/writeoff-list.md`。
- **变更**：仅 `console/theme/jarvis-theme.js` 与
  `console/theme/jarvis-future-theme.js`——Boss 面板/空间清单移除内部
  条目「主机命令白名单」「安装自检（生产预检）」（22 → 20，后端注册表
  `src/gateway/owner_entries.py` 同口径标 internal）；经典主题新增
  `fixEntryDedup()` 兜底：隐藏壳侧栏/设置目录的内部与已合并双门条目、
  设置目录「审批签发」改名「审批授权」、英文 Owner 标签/句内 Owner 改
  「机主」、移动品牌钮改标「贾维斯工作台」。#33 经逐门实测与深走记录
  冲突（导航门落点实为贾维斯页），未强行改名，冲突说明见销账表 D1。
  dist bundle 本体未动。
- **签章**：随变更重签（71 文件，指纹 `33e0c801f97f58d3…`）。
- **验证**：包内双主题逐面截图与销账表逐条比对（证据在仓库外
  `upgrade3-evidence/f2/shots/`）；相关测试子集全绿。

### 2026-11-21 · 第三季修复先行合并（F2 + F3 + F4）· 协调员合并重签

- **变更**：三线合并后的 console 树——F4 双主题 CSS 触控 44px
  （`jarvis-theme.css` / `jarvis-future-theme.css`）；F3 新增
  `console/theme/jarvis-i18n.js` 双语字典资产 + 双主题 overlay 注入
  （文件数 71 → 72）；F2 双主题 overlay 入口去重（见上一条）。
  dist bundle 本体未动，全部变更走 overlay 路线。
- **签章**：合并树随变更重签（72 文件，指纹 `805072c14fe433ba…`）。
- **验证**：合并后前端护栏五项复跑（见第三季修复先行报告）。

### 2026-11-22 · 第三季修复先行第二批合并（F1 + F5 + F7）· 协调员合并重签

- **来源**：万人深走 #1/#6（F1 角标真值链）、#5/#8/#9（F5 Boss 入口
  稳定性）、#32/#40（F7 向导回环修复）。逐项证据在仓库外
  `upgrade3-evidence/f1/`、`upgrade3-evidence/f5/`、`upgrade3-evidence/f7/`。
- **变更**：仅主题叠加层与 i18n 字典——`jarvis-theme.js`（F1
  `pollTodoCount` 改读 `/v1/a2a/notifications` 聚合 counts.total、
  counts 缺失回退 approvals/summary；F5 `ensureBoss` boot 后 30 秒
  幂等重申 + `navTo` 有界等待；F7 新增 `fixWizardGate` 破环）；
  `jarvis-future-theme.js`（F5 `findNavItem` 多词反查修复 +
  `ensureSpaceFallback` 平板固定空间入口）；双主题 CSS（F5 waiting
  反馈与平板段规则）；`jarvis-i18n.js`（F7 两条向导提示入字典）。
  dist bundle 本体未动，全部变更走 overlay 路线。
- **签章**：合并树随变更重签（文件数与指纹见本次签章提交）。
- **验证**：合并后全量门禁 + 前端护栏五项 + 正典包内终验，见仓库外
  《JARVIS-第三季-修复先行报告》。

### 2026-11-22 · 第三季 S3-1 · 降级基线 #10（主题叠加层）

- **来源**：万人深走 #10（降级文案提到 Key/配置但无「去填 Key」直达入口，12 人 sev2）。根因实测：V1.5 W5 的 fixChatKey 匹配表仅认 MockProvider 两条无 Key 文案（清单 20 条提 Key/配置/额度降级文案仅命中 2 条），且只扫工作台聊天面 .wb-msg——壳聊天错误面 .chat-error（Ya/Xa 文案：额度耗尽/Key 吊销/连不上/无自有 Key 等）从不在扫描内；落点只点侧栏「系统设置」，设置页已停在其他页签时落不到填 Key 面。证据在仓库外 `upgrade3-evidence/s3-1-deg/`。
- **变更**：仅 `console/theme/jarvis-theme.js`——fixChatKey 匹配改为降级清单正则 `JT_KEY_DEGRADE_RE`（与 `tests/test_s3_deg_key_entry.py` 清单同源锁定）；新增壳聊天 `.chat-error` 扫描（已有原生 action 按钮或预算原生面时不重复加）；落点改为 `gotoKeyFace`：导航后轮询激活「模型与 Key」页签（button.mp-tab）并滚动 `#settings-models` 卡入视口。dist bundle 本体未动，无后端文案变更（llm_support 的 MockProvider 标记为既有测试与故障分类器所钉，本批不改，仅锁其入口 eligibility）。
- **签章**：随变更重签（72 文件，指纹 `02e850abd9834080…`）。
- **验证**：包内网关实测（全新数据目录、无 Key 态）：未来/经典双主题聊天降级行均带「去填 Key」且点击到达填 Key 面（页签=模型与 Key、卡入视口、含输入框）；设置页预先切到「更多」页签后点击仍到达；壳聊天 .chat-error 合成额度文案亦带入口；全程零 pageerror。证据 `upgrade3-evidence/s3-1-deg/live-*.png` + `live-log.json`；自动化锁 `tests/test_s3_deg_key_entry.py`。
### 2026-11-22 · 第三季 S3-1 · 面板构成定版批（主题叠加层 + 后端注册表）

- **来源**：万人深走面板批 30 类（附录 A S3-1 面板批）+ #33 视图内品牌钮
  语义（F2 遗留）+ F5 遗留第 3 项（ensureAllScope 探测复核）。逐项证据在
  仓库外 `upgrade3-evidence/s3-1-panel/`。
- **变更**：后端注册表 `src/gateway/owner_entries.py` 为唯一数据源定版——
  新增「今日小结」技能条目（#36）、「系统状态与诊断」显示名收短为
  「系统状态」（#34，target 锚点不变）；双主题 overlay 面板清单同步
  （全部 20 → 21，DAILY 不变）；`jarvis-theme.js` 新增 `fixBrandButton`
  （#33：视图内品牌钮 `.wb-workspace-btn` 点击改回贾维斯主页/聊天主
  入口，与侧栏/移动导航「贾维斯」门语义对齐）；双主题 `ensureAllScope`
  作用域钮匹配治本（英文钮文案为「All · 27」带计数，旧匹配永不命中，
  改按首词匹配，探测口径对齐注册表 capability 条目）；
  `jarvis-i18n.js` 补「系统状态」译条。dist bundle 本体未动。
- **签章**：随变更重签（72 文件，指纹 `f72304decce1dbef…`）。
- **验证**：稳定网关双主题 × 桌面/平板/手机复测 + 逐项点击到达 +
  英文环境端到端（证据 `upgrade3-evidence/s3-1-panel/`）；注册表测试
  子集全绿；前端护栏五项复跑。

### 2026-11-22 · 第三季 S3-1 · 全线合并统一重签（协调员）

- **来源**：S3-1 七线（CR/RES/PUMP/PROB/DEG/PANEL/MIG）串行合入
  jarvis-s3 后，DEG 与 PANEL 两批各自签章在合并树上统一重签。
- **签章**：合并树重签（72 文件，指纹 `8083418ba56b9be3…`），
  console/console-contract.json 已更新；上两条各批指纹为其分线
  签章记录，合并树以本条为准。
- **验证**：合并后全量门禁 + 前端护栏五项 + 正典包内终验，见仓库外
  《JARVIS-第三季-S3-1报告》。

### 2026-11-22 · 第三季 S3-2 · 全线合并统一重签（协调员）

- **来源**：S3-2 手机批文（PUSH/PUSH2 两线）的前端变更——待批推送
  深链落点。其余各线（SIG/CHAN/CORR/EXEC/TEACH/BRIEF/D1）无前端
  改动。逐项证据在仓库外 `upgrade3-evidence/s3-2-push/` 与
  `upgrade3-evidence/s3-2-push2/`。
- **变更**：仅 `console/theme/jarvis-theme.js`——新增
  `openApprovalDeepLink()`：boot 时消费 `/?approval=<id>` 深链，
  workflow 审批导航到既有「待办审批」处置面；PUSH2 扩展 apr_* 闸门
  审批卡（查 `/v1/gate-approvals` 渲染人话卡 + 试用期达标进度，
  批/驳调闸门端点，与桌面端同一闸门账）。index.html 同载双主题
  脚本、深链逻辑只在此共用文件内，双主题同享。dist bundle 本体
  未动。
- **签章**：合并树统一重签（72 文件，指纹 `bf1a68480086613a…`），
  `api_contract=1`、`frontend_version=0.4.6` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS
  （重签后）；深链与闸门卡的真机双主题点击实测归真机验收（见
  《JARVIS-第三季-S3-2报告》真机待验清单）。

### 2026-11-22 · 第三季 S3-5 · NAMING 线命名终扫（主题叠加层）

- **来源**：S3-5 收尾命名终扫——登录页底部同意句仍带实现说明
  「…三端共用同一会话，权限判断始终在服务端完成。」（登录规格卡
  `docs/spec/SPEC-卡-登录页.md` §5 明令不许出现此类实现说明，并给
  简版同意行定版句）。逐项处置表在仓库外
  `upgrade3-evidence/s3-5-naming/disposition.md`。
- **变更**：仅主题叠加层——`console/theme/jarvis-theme.js` 的
  `fixLogin()` 新增同意句改写：命中原文（或其英译，防 i18n 先行
  翻译）时把 `.os-login-foot` 文本节点改成规格卡简版「登录即代表
  同意以同一账号在各端使用。」；`console/theme/jarvis-i18n.js`
  字典补该简版句的英译条目（旧句条目保留，改写前节点仍可译）。
  该句原文在 dist bundle 本体（`console/assets/index-*.js`），
  按红线不改 dist 本体、只走 overlay。dist bundle 本体未动。
- **签章**：随变更重签（72 文件，指纹 `f832d11ea695cb63…`），
  `api_contract=1`、`frontend_version=0.4.6` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项复跑
  （结果见仓库外 `upgrade3-evidence/s3-5-naming/test-rerun.log`）；
  overlay JS `node --check` 通过。合并时由协调员在合并树统一重签，
  本条指纹为分线签章记录。

### 2026-11-22 · 第三季 A3 · 前端源码重建与正典切换（console-src 落地）

- **来源**：第三季定版第三节 A3（Hughes 2026-11-22 令提前开工，不等 11-24 窗口）：按 wb DOM 契约重建可维护源码 + 连接中心/操作台/治理面三 UI 层合并 + 回植两项丢失件。施工与验收全程见《JARVIS-第三季-A3报告.md》与仓库外 `upgrade3-evidence/s3-a3-*`。
- **变更**：新增 `console-src/`（Vite + React + TS；注册页面 27 = wb 23 页 + 三新面）；`console/` 整体切换为新构建产物（assets 由 44 个 wb 压缩文件换为 30 个新构建 chunk；主题四文件 + i18n + PWA 文件逐字保留）；旧 dist 快照存证据、git 历史可回滚。回植两项：首启向导时区步（全新数据目录端到端回读实测通过）、Backup 导出确认范围文案（弹窗 13 条逐字对后端收集口径）。后端仅新增两条路由（`/v1/chat-nav/open-view`、`/v1/governance/claims`，OpenAPI 682 → 684）。
- **签章**：切换后统一重签（58 文件，指纹 `c0eab15030c331d7…`），`api_contract=1` 沿用；`frontend_version` 记 `0.6.0-a3`（新构建出身标记；该字段仅进状态展示、无数值比较用途）。
- **验证**：全量门禁 10881 passed / 3 failed（2 条满载抖动空载单跑通过；1 条 shelf[gitlab] 组合干扰在 S3-5 基线树以同组合复现，属既存潜伏、与本批无关）；重签后护栏五项全 PASS；新旧逐面比对账本逐项定性与包内复验见 A3 报告；wb 壳平板挂载不稳在新构建上 834/820 两宽度各 30/30 往返全过——销账。

### 2026-11-22 · 第三季收官 R1 · 修复批（G2/G6/F-02/G4/G5/G1 + 审批接线）

- **来源**：R1 首轮测试确认缺陷批（VISUAL-GAP G1/G2/G4/G5/G6、REGISTRY F-02、A3 遗留 5 审批全链）。逐项修复与复验证据在仓库外 `upgrade3-evidence/closing/r1/fix/`（FIX-REPORT.md）。
- **变更**：仅 `console-src/` 源码 + 主题 i18n 资产，经 stage 管线重建——Workbench 按后端 SSE 契约逐事件解析（禁原文直出）+ 审批卡改走真实端点（GET /v1/approvals 列表、/{id}/approve|reject）；App 未知面 id 改「页面不存在」面（不再静默回落工作台）；三新面根类名去 wb-main + styles.css 子面全宽/壳满高/html 主题底色（G4/G5）；lib/ui DataView 通用层内部字段过滤 + 键名人话映射（G1 有界处理）；`console/theme/jarvis-i18n.js` 补齐 console-src 登录/向导全串字典 + 开关无锚点时浮动兜底（G6）。后端变更（不在本节登记范围）：chat 无 Key 口径统一（P2-3）、身份注册表撕裂尾行抢救（P1-1）、每日小结人话化（G3），见 FIX-REPORT。
- **签章**：随变更重签（58 文件，指纹 `c66e07f98d8ae705…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：重签后护栏五项与包内复验（API 104 口径 + 冒烟 14+2）见 FIX-REPORT。

### 2026-11-23 · 第三季收官 R1 · 复验线跟进修复（G7 审批卡竞态）

- **来源**：R1 修复批复验线包内实测——审批卡在工作台聊天间歇不出现（4 次加载 1 次）：`Workbench` 首屏并发拉取中，聊天历史以整表 `setMsgs(h)` 替换写入，晚于审批列表返回时把已追加的审批卡消息冲掉。
- **变更**：仅 `console-src/src/pages/Workbench.tsx` 一行——历史写入改为合并式（历史在前，已追加的审批卡消息保留），经 stage 管线重建。其余修复项未动。
- **签章**：随变更重签（58 文件，指纹 `71fb5e5fbc56dcae…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：护栏五项全 PASS；包内复验（审批卡多次加载稳定出现 + 点击走真实端点）见仓库外 `upgrade3-evidence/closing/r1/fix/` 复验记录。

### 2026-11-23 · 第三季收官 R2 · DEG 落点锚点回植（settings-models）

- **来源**：收官 R2 根因线——`tests/test_s3_deg_key_entry.py` 两条自 A3 正典切换（646a69a5）起潜伏失败。互证：A3 前一提交（5335afb0，wb dist）该文件 7/7 通过，646a69a5 起同两条失败至 HEAD。根因之一为回植遗漏：S3-1 DEG 的 overlay 落点 `focusKeyFace` 依赖 `#settings-models` 卡锚点，wb Settings 面有此锚点；console-src 重建的 Settings 面只剩「模型与 Key」标题与一行指引，锚点丢失，点「去填 Key」后轮询 5 秒无果、落不到卡面（A3 遗留 2「锚点保留使 overlay 钩子不断」同类）。
- **变更**：仅 `console-src/src/pages/Settings.tsx` 一处——「模型与 Key」段落包入 `<section id="settings-models">`，经 stage 管线重建。内容级对账（去哈希名比对）：除 Settings chunk 外全部 chunk 与 index.html 归一化后逐字相同，theme 目录逐字相同。ModelManager 表单深化仍按 A3 遗留 3 待收官后裁定，本批只回植锚点、不做表单。
- **签章**：随变更重签（58 文件，指纹 `c153f1656015c046…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：证据在仓库外 `upgrade3-evidence/closing/r2/deg/DEG-REPORT.md`（根因互证、测试迁移与验证矩阵）。

### 2026-11-23 · 第三季收官 R2 · 安全轨修复一（审批卡可撤性明示）

- **来源**：收官 R2 安全轨 #27-4【中】——gateway 审批详情 `_enrich` 无 reversibility 字段，机主批准时看不到动作可否反悔。分类正本：仓库外 `upgrade3-evidence/closing/security/r2/results/remedy-table-27-4.md`。证据与修复报告在仓库外 `upgrade3-evidence/closing/r2/security-fix/SECFIX-REPORT.md`。
- **变更**：仅 `console-src/src/pages/Workbench.tsx` 一处——审批卡（双主题共用卡面）在说明下新增可撤性一行，渲染后端富集的 `reversibility`（标签 + 补救一句话；字段缺失时按「不可撤销」兜底明示），经 stage 管线重建。后端变更（不在本节登记范围）：`src/gateway/approvals.py` 集中分类映射 + `_enrich` 富集，见 SECFIX-REPORT。
- **签章**：随变更重签（58 文件，指纹 `3d168a023787932d…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 Workbench chunk 可读到可撤性字段渲染（`wb-approval-reversibility`）；护栏五项复跑见 SECFIX-REPORT。

### 2026-12-01 · 第三季收官 R5 · 修复批 Fix-C（console：英文 + 美学 + 老化 + UI）

- **来源**：R5 排名 R5-12/R5-13/R5-17/R5-18/R5-20/R5-23/R5-24a——英文轮 B-01 18 条卡内未译串、美学红线 5 项（R-03/R-02/R-12/R-20/R-13）、英文校对余项（B-12/B-17/B-08/A-01/A-03/A-07/A-12/A-13/A-19）、触控三宽度与主题切换单向（R5-20）、UI 缺失三项（F08/F09/F10）、四类数据无自动清理（R5-24a）。证据在仓库外 `upgrade3-evidence/closing/r5/`。
- **变更**：仅 `console-src/` 源码 + 主题资产 + 保留后端，经 stage 管线重建——i18n 字典补 18 条 + toast/Pattern 兜底；登录 tab 选中态与提交钮同一强调色渐变（双主题各一色）；空面 13 键中文标签 + 内部值整行隐藏 + 句中 /v1/… 脱敏；空态带刷新/返回工作台；审批卡四态标签（待批/已批准/已拒绝/已过期）+ 决定后按钮禁用；加载面骨架屏（App/States/StateView 三处）；知识搜索改 POST + 上传入口；用量页补 layer0/unit-cost；时区 SELECT ≥44px；未来主题开关挂进页签行（双向可见可点）+ 我的空间页脚退出登录/打印；工作台历史滚动加载（首屏 50 条 + IntersectionObserver 续取）+ 打印钮；截断工具类 + 作者列不换行 + 长 token 断行 + @media print。后端新增 `src/data_retention.py`（四类按保留期清理，默认各 365 天，环境变量可配；企业库只硬删已软删文档）与每日 03:30 作业 `jarvis.retention.daily`。内容级对账（去哈希名比对）：抽查 About/OpsPage 两 chunk 逐字相同，Workbench 仅含新实现；theme 目录仅四处改动文件有差。
- **签章**：随变更重签（58 文件，指纹 `fa309e7689a2060b…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。注：基线 7df13d9d 的签章自 4963cc6e 起未刷新（签 3d168a02… vs 7df13d9d 实际指纹 40ddefc8…），R4 rebuild 未重签；本次重签一并纠正。另：验证中发现 B-01 属性翻转（工作台品牌钮 aria-label/title 被主题 tick 反复写回中文，见本节补记），只改 `console/theme/jarvis-theme.js` 一处（fixBrandButton 缺失时才填），stage 重建后 vite 产物字节一致、仅主题文件有差，随本次重签（指纹 ed9c2a43… → fa309e76…）。
- **验证**：构建产物 grep——wb-skeleton / window.print / wb-approval-status / wb-load-more / @media print 均在位；保留测试 `tests/test_data_retention.py` 12/12 通过；排程器既有测试 29/29 通过；护栏五项全 PASS；网关/浏览器验证（英文轮抽查、美学重拍、触控复查）待点火门开后补。

### 2026-12-02 · 第三季收官 R6 · 收尾修复批 C 线（C-1613 本地模型缺失降级态）

- **来源**：主线裁定文书 `closing/r6/R6-主线裁定-6项-补记.md` 裁定 3（实现降级态，不从注册表移除）；注册表 `closing/corners/corner-registry-v1.csv` 第 1614 行 C-1613。执行记录在仓库外 `upgrade3-evidence/closing/r6/R6-收尾修复批-C线-C1613-记录.md`。
- **变更**：仅 `console-src/src/pages/ModelManager.tsx` 一处——新增 `LocalDegraded`，取 `GET /v1/models/local`，`reason == local_model_missing` 时渲染 `role="alert"` 的 `wb-notice` 横幅（人话 + “本地模型 0 个”真值计数 + `ollama pull qwen2.5:3b` + “重新检查”按钮 + 指向下方「发现模型」）；可用时不渲染。经 stage 管线重建并 promote 到 `console/`（30 个 assets 全量换哈希名，内容除导入哈希外逐字一致；文件数 58 不变）。后端变更（不在本节登记范围）：`src/ai/model_discovery.py`（`local_model_missing` 映射）、`src/gateway/models.py`（`GET /v1/models/local` + discover 审计行），见执行记录。
- **签章**：随变更重签（58 文件，指纹 `c2bee3e5d43d2165…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 ModelManager chunk 可读到「本地模型未装」「ollama pull qwen2.5:3b」与 `/v1/models/local` 调用；新测试 `tests/test_r6_fix_c1613.py` 8 项 + 敏感路由 + 网关模型 API 回归共 92 项全过；`check_frontend_guardrails.py all --strict` 全 PASS；单网关定向复验见执行记录 §4。

### 2026-12-02 · 第三季收官 R6 · 收尾修复批合并重建（A 线 W7 + B 线 Fix-D + C 线 C-1613）

- **来源**：R6 收尾修复批三线全部完成（协调员 9643272c），主线 cherry-pick 入主树（A 16 commits 至 e56ef22e、B 6268865f、C 1e9f1909；三线文件零重叠，共 54 文件 +567/−77），再按本文件 §3 走 stage 管线从合并后 console-src 重建 console/ 并 promote。执行记录在仓库外 `upgrade3-evidence/closing/r6/R6-收尾修复批-记录.md`（67 行）。
- **变更**：`console-src/` 源码经 stage 管线重建——A 线 W7 美学项（App.tsx、lib/ui.tsx、styles.css、stage.mjs）+ C 线 ModelManager.tsx（LocalDegraded 横幅，见上一条）；主题层逐字复制（A 线改动的 jarvis-theme.css/js、jarvis-future-theme.css/js + 新增 xiaotie-nobg.webp）；30 个 assets 全量换哈希名。B 线仅改后端保留配置，不涉 console。后端变更（不在本节登记范围）：C-1613（model_discovery.py、gateway/models.py）、Fix-D（retention_days 30→7、max_backups 7），见执行记录。
- **签章**：随变更重签（59 文件，指纹 `2b7c8359cd3908b8…`，原 `c2bee3e5d43d2165…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 58 → 59（A 线 W08 新增 console/xiaotie-nobg.webp，11fd15a3 时无此文件）。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（686 paths，0 ghosts，0 missing）；合并后主树定向测试 42 项全过（C-1613 8 项 + content_patrol + morning_brief）；A 线克隆内复验 18/18、C 线三套件 92 项全过（见执行记录）。

### 2026-12-02 · Step 1 Gmail 加建（连接中心 gmail provider + 前端入口）

- **来源**：主线 Step 1 首件派单（执行简报 `closing/gap-closing/step1-gmail-build-brief.md`）；核验记录 `closing/gap-closing/step1-gmail-verification.md`（连接中心无 Gmail、无 refresh；GmailClient 只认环境变量）。执行记录在仓库外 `upgrade3-evidence/closing/gap-closing/step1-gmail-JOURNAL.md`。
- **变更**：仅 `console-src/src/pages/ConnectionsPage.tsx` 一处——`OAUTH_SERVICES` 加 `"gmail"`（复用现有 startOAuth 流程）；经 stage 管线重建并 promote 到 `console/`（30 个 assets 全量换哈希名，内容除导入哈希外逐字一致；文件数 59 不变）。后端变更（不在本节登记范围）：连接中心加 gmail provider + refresh 自动续期 + GmailClient 改读连接中心凭据，见执行简报。
- **签章**：随变更重签（59 文件，指纹 `7a0dcc640cc15d4a…`，原 `2b7c8359cd3908b8…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 ConnectionsPage chunk（`ConnectionsPage-CgZ9rxHi.js`）含 gmail 入口；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（686 paths，0 ghosts，0 missing）。

### 2026-12-03 · Step 1 Notion 加建（连接中心 notion provider + 前端入口）

- **来源**：主线 Step 1 派单（执行简报 `closing/gap-closing/step1-notion-build-brief.md`）；核验记录 `closing/gap-closing/step1-notion-verification.md`（982 行适配器全功能但未接任何东西：无 provider、无网关路由、无前端入口、无环境变量）。执行记录在仓库外 `upgrade3-evidence/closing/gap-closing/step1-notion-JOURNAL.md`。
- **变更**：仅 `console-src/src/pages/ConnectionsPage.tsx` 一处——新增「连接 Notion」表单（Integration token 口令型输入 + 分享说明，仿 WordPress 表单；走 `POST /v1/connection-center/notion/connect`）；经 stage 管线重建并 promote 到 `console/`（30 个 assets 全量换哈希名，内容除导入哈希外逐字一致——About chunk 抽查 753 字节；文件数 59 不变）。后端变更（不在本节登记范围）：连接中心加 notion provider（API Key 型，vault `connctr/notion`）+ 网关 `/notion/connect`、`/notion/search`、`/notion/pages/{page_id}`，见执行简报。
- **签章**：随变更重签（59 文件，指纹 `0d499b86db55df63…`，原 `7a0dcc640cc15d4a…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 ConnectionsPage chunk（`ConnectionsPage-CDO-Twbr.js`）含 Notion 入口（旧 chunk 0 处）；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（689 paths，0 ghosts，0 missing）。
### 2026-12-02 · Step 1 Slack 加建（连接中心 slack provider + 前端入口）

- **来源**：主线 Step 1 派单（执行简报 `closing/gap-closing/step1-slack-build-brief.md`）；核验记录 `closing/gap-closing/step1-slack-verification.md`（适配器 775 行全功能、但无 provider、无网关路由、无前端入口、无环境变量、无生产调用方）。执行记录在仓库外 `upgrade3-evidence/closing/gap-closing/step1-slack-JOURNAL.md`。
- **变更**：仅 `console-src/src/pages/ConnectionsPage.tsx` 一处——新增 Slack 连接表单（Bot Token + Signing Secret，复用 WordPress 表单样式，调 `POST /v1/connection-center/slack/connect`）；经 stage 管线重建并 promote 到 `console/`（30 个 assets 全量换哈希名，文件数 59 不变）。后端变更（不在本节登记范围）：连接中心加 slack provider + 网关发消息/读历史端点 + 入站接收端（Events API + 交互回调），见执行简报。
- **签章**：随变更重签（59 文件，指纹 `81a8108f7a45e588…`，原 `7a0dcc640cc15d4a…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 ConnectionsPage chunk（`ConnectionsPage-BKGqZyBd.js`）含 Slack 入口（`bot_token` / `signing_secret` / `xoxb-` / 「连接 Slack」）；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（686 paths，0 ghosts，0 missing）。
### 2026-12-03 · Step 1 Notion + Slack 合树重建（主线合并重签）

- **来源**：主线合树 Notion（`ce0f86c2`）与 Slack（`2b1826f9`）两建造——两 clone 各自重建的 `console/` 互不含对方表单，合树后必须从合并后的 `console-src` 重建；另含 Slack 演示种子诚实性修正（`333528bc`）。
- **变更**：`console-src/src/pages/ConnectionsPage.tsx` 合并冲突已手工消解——Notion 与 Slack 两表单并存（三 `connect*` 函数：WordPress / Notion / Slack；合树时 `connectNotion` 与 `connectSlack` 共用尾行曾被误作共享上下文，逐函数补全 `reload()` + `catch` + 闭合，括号 96/96 平衡）；`src/integrations/connection_center.py` 的 PROVIDERS 合并时 Notion 条目曾丢关闭行（两条目共用 `token_non_expiring` 尾行被 diff 认作公共上下文），已补回；`openapi.yaml` 按脚本维护模式从合树后运行时重生成（694 paths，Notion 3 路 + Slack 5 路全在）；faq「预置集成」行按合树后实态重写（Slack、GitHub、Notion 均经连接中心接通）。
- **签章**：随变更重签（59 文件，指纹 `4d693107eefb234f…`，原 `0d499b86db55df63…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：构建产物 ConnectionsPage chunk 含「连接 Notion」与「连接 Slack」双入口；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（694 paths，0 ghosts，0 missing）。

### 2026-12-03 · 改名 B 线：产品名 → Jarvis（console-src + 根文件 + 主题资产）

- **来源**：重建总协调员改名派单（工人 B 分片：console-src/** + 仓库根文件；分支 jarvis-v1-rebuild，父级 e84ac172）。
- **变更**：机械改名 459 处 / 43 文件——console-src 仅 `src/auth.ts` 8 处（会话键与令牌头）；根文件 37 个 425 处（环境变量、配置键、路径、产品名）；`nginx.conf` 内站点配置 6 处；主题叠加层（`console/theme/` 三文件 17 处）与 `console/sw.js`（3 处）同步改名（会话键与令牌头须与 `auth.ts` 一致，缓存命名空间同步）；另 `pyproject.toml` 一处机主占位名 Joseph → Hughes。文件名两处随改名调整（根启动器 .bat 与 nginx 站点配置各一）。源码树网关启动器 .bat/.sh 两文件因与已存在的 `start-jarvis.bat`（另一启动器：桌面壳入口）重名而保留文件名，其引用一并保留（17 处残留，待协调员裁定）。其余构建产物由 stage 管线重建（30 个 assets 全量换哈希名，文件数 59 不变）。
- **签章**：随变更重签（59 文件，指纹 `4db179d226df7083…`，原 `4d693107eefb234f…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用；签章 schema 沿用旧值（`src/upgrade/console_contract.py` 的 CONTRACT_SCHEMA 属 src 分片，待该线改名）。
- **验证**：构建产物 `index-DA7ui9Uv.js` 含新令牌头（旧 chunk 0 处）；`console-next/` 改后旧名字符零命中；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（694 paths，0 ghosts，0 missing；系统 Python 缺 fastapi，改用既有测试 venv `/home/hatch/.venv-c1613-test/bin/python` 运行）。

### 2026-12-03 · 改名汇总：重签（CONTRACT_SCHEMA → jarvis.console-contract/1）

- **来源**：重建总协调员改名汇总（分支 jarvis-v1-rebuild，父级 e84ac172）。
- **变更**：仅签章 schema 改名——`src/upgrade/console_contract.py` 的 CONTRACT_SCHEMA 由工人 A 从 `liuhao.console-contract/1` 改为 `jarvis.console-contract/1`；控制台资产本身自 B 线重建后未动（59 文件），故指纹不变（仍为 `4db179d226df7083…`），`api_contract=1`、`frontend_version=0.6.0-a3`、`built_at=2026-12-03T14:23:38Z` 沿用。另：网关令牌头改名 X-Jarvis-Token，旧头 X-Liuhao-Token 保留为回退（policy.py LEGACY_TOKEN_HEADER），openapi.yaml 已重生成（694 paths）。
- **验证**：重签脚本复算指纹与 B 线一致；`verify_openapi_contract.py` 重生成 694 paths。

### 2026-12-03 · 重建线操作台阶段：Workbench 重做 + ③⑤⑪⑬ 四后端端点 + 5 新面

- **来源**：重建线操作台阶段（分支 jarvis-v1-rebuild；Hughes 2026-12-03 06:14 令操作台按 Grok Bot 最新样子；⑩ 出厂默认编队 Hughes 09:44 否决，永不加种子）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/JOURNAL.md` §十二–§十四与 `closing/rebuild/work/` 四份后端报告 + `frontend-REPORT.md`。
- **变更**：后端新增 4 个网关路由模块（`src/gateway/approvals_center.py` 审批聚合 + 三档语义、`usage_summary.py` 用量汇总、`verification.py` 验证清单、`inbox.py` 收件箱），挂载于 `src/gateway/main.py`；`console-src/` 重做 Workbench（Bot 列表即导航 + New Bot 弹窗 + 默认两栏 + 320px 详情窗格按需滑入 + 流内审批卡三档）并新增 Approvals / Routines / Usage / Verification / Inbox 五面（registry.ts 注册），Settings 页新增「Vault（凭据库）」正名一节；经 stage 管线重建并 promote 到 `console/`（assets 30 → 35，5 个新分块；文件数 59 → 64）。
- **签章**：随变更重签（64 文件，指纹 `f7f28f52030fec91…`，原 `4db179d226df7083…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。注：首签指纹 `c197672b76cbba0a…` 为前端重做直出版；收口复核发现重做误删主题叠加层钩子（`wb-workspace-btn` / `wb-dot`），按旧版原样恢复（品牌钮、Bot 行圆点、Bot 行 `wb-bot` 类、我的空间列表）后二次重签为本指纹。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS（首签时 dom 项 FAIL 两组，钩子恢复后复跑全过）；`verify_openapi_contract.py` PASS（711 paths，0 ghosts，0 missing；重生成前 17 条缺失均为本阶段新增路由）；后端 4 模块新测试 38 项 + 邻域过滤扫全过；ContractFixtures 12 个隐藏 span 在位。

### 2026-12-04 · 能力阶段真调度器：Routines 页加自然语言时间 + 执行窗口 + 手动/自动

- **来源**：能力阶段宪章决定 ④ 第一项（分支 jarvis-capabilities；父 HEAD b3d66c98）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CAPABILITIES-PHASE-JOURNAL.md`。
- **变更**：仅 `console-src/src/pages/Routines.tsx`——新建表单加自然语言时间输入（优先于 cron）、执行窗口起止、自动运行开关；行展示真实模式标签（已停用 / 手动 / 自动）与窗口；启用/停用与改手动/改自动分开；“改时间/窗口”行 PATCH `schedule_text` + 窗口。经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；全部 chunk 哈希随重建刷新，Routines 分块含 `schedule_text` / `window_start` / `auto_run`）。
- **签章**：随变更重签（64 文件，指纹 `b44b61de04b89e7…`，原 `f7f28f52030fec91…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（715 paths，0 ghosts，0 missing；新增 4 条 `/v1/scheduler/*` 路由）；烟测 `tests/test_scheduler_smoke.py` 29 项全过。

### 2026-12-04 · 控制台 v1.0 A8 + 303（G7）：实时电脑视图 + 接管 UI

- **来源**：控制台 v1.0 批次，审计 `CONSOLE-V10-audit-frontend.md` §A8/§303（A8 电脑区占位「未接实时流」；303 零接管 UI）；后端审计 §303 已 PRESENT，无后端改动。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G7-JOURNAL.md`。
- **变更**：仅 `console-src/` 源码，经 stage 管线重建并 promote 到 `console/`（assets 35 个全量换哈希名，文件数 64 不变）——新增 `src/components/LiveComputer.tsx`（轮询 `GET /v1/ops/bots/{bot_id}/observe`，运行中每 3 秒，终端式渲染执行日志；空闲显示「当前没有正在执行的任务」；回放链接去操作台只读回放）；`Workbench.tsx` 仅两处（import + `:104` 占位换 `<LiveComputer/>`）；`OpsPage.tsx` 加接管/交还按钮（调 `POST /v1/ops/bots/{id}/takeover` 与 `/release`）与「已接管 · 暂停派活」徽标（取 `fleet_view` 已有的 `taken_over` 字段）；`styles.css` 追加终端样式五条。无远程桌面/屏幕共享；无新增路由。
- **签章**：随变更重签（64 文件，指纹 `89c19d8ce85744fe…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS；新测试 `tests/test_v10_takeover_ui.py` 7 项全过；网关冒烟 takeover→observe→release 往返 + `smoke_release_ui.py` 三屏零 pageerror（见 G7 期末报告）。
### 2026-12-04 · v1.0 控制台前端打磨 G1：A1 拖拽排序 + A2 新建 Bot 去简报 + A3 详情滑入动画 + A6 常驻用量 + B15 健康条

- **来源**：v1.0 控制台批前端打磨 G1（分支 jarvis-console-v10-g1；父 HEAD 2ae9707a）。审计依据在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-audit-frontend.md`（A1/A2/A3/A6 PARTIAL、B15 MISSING）；执行记录在 `CONSOLE-V10-G1-JOURNAL.md`。
- **变更**：仅 `console-src/`——`src/pages/Workbench.tsx`（A1：Bot 行/分组头 HTML5 拖放，行间插入继承分组与置顶态、拖到组头追加进组、底部落点移出分组，分组头互拖重排分组；持久化走已有端点 `POST /v1/workbench/bots/reorder` + `POST /v1/workbench/groups/reorder`，换组/换置顶先 `PATCH /v1/workbench/bots/{id}`，搜索时禁用拖拽；A2：新建 Bot 弹窗删简报 textarea，`createBot` 只 POST `{name, shape, color}`；A3：详情窗格关闭时先 260ms 向右滑出再卸载，打开时滑入；A6/B15：左栏底部新增常驻用量数字与主机健康条）+ 新文件 `src/components/UsageFigure.tsx`（60 秒轮询 `GET /v1/usage/summary?days=1`，加载/失败显 "—"，费用 null 显「未知价」）与 `src/components/HealthBar.tsx`（30 秒轮询 `GET /v1/system/health`，端点未就绪时全 "—" +「健康检查未就绪」，绝不伪造数值）+ `src/styles.css`（`.wb-detail` 滑入关键帧与滑出过渡，320px 宽与移动端固定悬浮规则不变；拖拽落点指示与底部数字样式，均用 `--os-*` 主题变量，两主题可见）。后端零改动（`/v1/system/health` 由 G4 并行建设，本批前端只做未就绪态）。
- **签章**：随变更重签（65 文件，指纹 `0d512f650c1769d5…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 64 → 65：vite 将 `api` 模块拆为独立共享 chunk `api-*.js`（HealthBar/UsageFigure 与 Workbench 共用），assets 35 → 36。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS；网关 9111 冒烟 + `scripts/smoke_release_ui.py` 三屏零 pageerror（截图已目检）。
### 2026-12-04 · 控制台 v1.0 A7 Vault：凭据库后端 + 设置页条目 UI（G2）

- **来源**：控制台 v1.0 批次 A7（分支 jarvis-console-v10-g2；父 HEAD 2ae9707a）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G2-JOURNAL.md` 与 `CONSOLE-V10-G2-期末报告.md`。
- **变更**：后端新增 `src/gateway/vault.py`（`/v1/vault/entries*` 五端点：列表/新建/单条/修改/删除；登录/卡片/联系人三类；条目 JSON 整体 AES-GCM 加密存本地 SecretStore，密钥名 `vault/entry/<id>`；列表只出掩码值，完整凭据只在单条 GET 由 Owner 取回；Owner 专属），挂载于 `src/gateway/main.py`；`console-src/` 新增 `src/pages/VaultSection.tsx`（按类型分组列表、添加/编辑/删除表单、掩码显示、「查看完整」单条取回），`Settings.tsx` 的 Vault 段落节替换为该组件。经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；全部 chunk 哈希随重建刷新，Settings 分块含 `/v1/vault` 与「查看完整」）。
- **签章**：随变更重签（64 文件，指纹 `8babda5afa8274f0…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。注：首签误用裸相对路径作指纹键（`76e0d2c3…`），与护栏 `console_files_under` 的 `console/` 前缀键空间不一致，护栏 fingerprint FAIL 后按护栏口径重签为本指纹。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（717 paths；新增 2 条 `/v1/vault/*` 路由）；新测 `tests/test_v10_vault.py` 8 项全过；网关 9112 烟测 + `smoke_release_ui.py` 三屏零 pageerror，Settings Vault 截图已目检。
### 2026-12-04 · v1.0 控制台批 G3：301 审批限额 + 302 自动选模型

- **来源**：v1.0 控制台批实施员 G3（分支 jarvis-console-v10-g3，父 HEAD 2ae9707a）；审计 `CONSOLE-V10-audit-backend.md` §301/§302 与 `CONSOLE-V10-audit-frontend.md` §301/§302；执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G3-JOURNAL.md`。
- **变更**：仅 `console-src/src/pages/` 三处——`OpsPage.tsx` 每助手卡加 `BotBudget`（读 GET `/v1/employees/{name}/budget` 当前上限+已用+剩余，输入 + 「设上限」PUT 同端点 `{cost_limit}`）；`Routines.tsx` 新建表单加费用上限 + 结算周期（day/week/month），行展示上限，行内编辑可改上限/周期；`ModelManager.tsx` 加 `AutoPickSection`（自动选模型开关 GET/PUT `/v1/models/auto-pick/settings` + 试算框 POST `/v1/models/auto-pick`，显示选中模型 + 难度 + 节省/未知价）。经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；OpsPage/Routines/ModelManager 三分块含新串，其余 chunk 除导入哈希外逐字一致；theme 目录逐字相同）。
- **签章**：随变更重签（64 文件，指纹 `7ff741e0767f2750…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（717 paths，0 ghosts，0 missing；新增 `/v1/models/auto-pick` 与 `/v1/models/auto-pick/settings` 两路径）；新测试 `tests/test_v10_limits_autopick.py` 16 项全过；网关冒烟见 G3 期末报告。
### 2026-12-04 · v1.0 控制台批 G5（A10）：共享话题 UI + 共享技能库视图

- **来源**：v1.0 控制台批 item A10（审计 `CONSOLE-V10-audit-backend.md` §A10 / `CONSOLE-V10-audit-frontend.md` §A10；后端技能库 PRESENT、共享话题 MISSING；前端能力中心只有 DataView 泛型 dump）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G5-JOURNAL.md`。
- **变更**：仅 `console-src/` 源码，经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；全部 chunk 哈希随重建刷新）——新增 `src/components/SharedThread.tsx`（共享话题：话题列表+新建、参与者头像、逐条 Bot 署名、交接控件、发言框；交接事件行渲染）；`src/pages/CapabilityCenter.tsx` 改为技能库视图（每技能一张卡片：名/描述/版本/已绑 Bot/用量 runs_started、「全 Bot 共用」标记；本地目录安装、文件导入、本地安装、按 Bot 绑定/解绑）；`src/pages/Workbench.tsx` 最小清楚标记的接入（导航「共享话题」+ 条件渲染，聊天主逻辑未动）。后端变更（不在本节登记范围）：`src/gateway/shared_threads.py`（5 端点）+ `src/ai/conversation_store.py`（shared_threads/shared_thread_messages 两表），见 G5 期末报告。
- **签章**：随变更重签（64 文件，指纹 `55e715cdf4823f74…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。注：首签 `f6222b84bd5890a1…` 后复核发现 SharedThread 新建后整页重载会把用户踢回工作台聊天，改为就地刷新列表并直接打开新话题（二次重签 `e8c73c96eac4489e…`）；随后又修了消息行头像与作者名重叠（头像改嵌进作者列）与发言/交接后列表条数不刷新（三次重签 `9807d207816b7798…`）；作者列 18px 字母头像仍把三字名截成「跟单…」，改为 14px 无字色点（四次重签 `1266651f560ffb55…`）；最后作者列字号 13px 才使「跟单Bot」全名可读，本次五次重签为本指纹。
- **验证**：构建产物 Workbench 分块含「共享话题」「交接话题」、CapabilityCenter 分块含「全 Bot 共用」；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（见 G5 期末报告）；新测试 `tests/test_v10_shared_thread.py` 9 项全过；包内冒烟三屏零 pageerror（见 G5 期末报告）。
### 2026-12-04 · 控制台 v1.0 批 G4 · B11 每 Bot 模型选择器（ModelManager 接入）

- **来源**：控制台 v1.0 批 G4（B11 每 Bot 模型前端部分；后端见 `src/gateway/employees_ext.py` 的 `GET/PUT /v1/employees/{name}/model` 与 `src/gateway/chat.py` 回落）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G4-JOURNAL.md`。
- **变更**：仅 `console-src/`——新增 `src/components/BotModelPicker.tsx`（每 Bot 一行：Bot 名 + 模型下拉 + 当前值；下拉调 `PUT /v1/employees/{name}/model`，空值 = 清除回全局默认；读 `GET /v1/employees` 名册摘要的 `model` 与 `GET /v1/models` 模型列表）；`src/pages/ModelManager.tsx` 接入 `<BotModelPicker/>`（在 `LocalDegraded` 之后）。Workbench.tsx 未动（G1 拥有，详情面板接线由协调员合线时做）。经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；全部 chunk 哈希随重建刷新，ModelManager 分块含 `BotModelPicker` / `每 Bot 模型` / `wb-bot-model-picker`）。
- **签章**：随变更重签（64 文件，指纹 `45738b538909c80c…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；构建产物 ModelManager chunk 含选择器三处标记；网关冒烟见 G4 期末报告。
### 2026-12-04 · v1.0 控制台前端打磨 G8：未来主题宽屏用量/健康叠加条

- **来源**：G1 报告遗留（协调员核实）：G1 的用量/健康两数字挂在 `.wb-rail-bottom`，未来主题桌面 ≥1100px 时整栏被 `body.jf-on .wb-rail{display:none!important}` 藏掉，A6/B15 在未来桌面未满足。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/CONSOLE-V10-G8-JOURNAL.md`。
- **变更**：仅 `console/theme/` 叠加层——`jarvis-future-theme.js` 新增 G8 节（`jf-on` 且视口 ≥1100px 时把已渲染的 `.wb-usage-figure` 与 `.wb-health-bar` 两个节点移入新建的 `#jf-rail-strip`，挂 `.wb-shell` 内、中央舞台顶部；移动不复制，React 轮询跟节点走、数值实时；窄屏/经典时移回栏底 Boss 卡之前；150ms 去抖 `resize` 监听 + `ensureAll()` tick 复核）；`jarvis-future-theme.css` 加条带规则（绝对定位胶囊 `top:6px; left:366px; right:338px`，不压中央语音钮与左栏聊天输入框；条带内数字去边线、11px）。后端零改动（`/v1/system/health` 仍由 G4 建设，未就绪态沿用 `HealthBar` 自身的 "—" +「健康检查未就绪」）。
- **基线 dist 说明**：合线 tip `a50d1244` 的 `console/` dist 仍是 G1/G6/G7 cherry-pick 之前的旧版（提交说明写明 dist 在 batch close 时统一重建），内无两数字、条带无节点可移；本线按任务书跑 `stage.mjs` 从已合线源码重建并 promote（`console-src/`/`src/` 未动一行），再重签。协调员合线时可按原计划在 batch close 再重建一次。
- **签章**：随变更重签（65 文件，指纹 `998b814b73cee30e…`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 64 → 65 为重建所致（与 G1 所述 `api` 共享 chunk 拆分一致）。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；过滤 pytest（`test_console_dist_contract` + `test_console_invariants` + `test_upgrade_console_contract`）26 项全过；网关 9118 实测 + `scripts/smoke_release_ui.py` 三屏零 pageerror；宽屏 1280×800 与 1440×900 截图已目检：条带一行可读「用量（近 1 天） 调用 0 费用 $0 用量与成本 主机健康 CPU — 内存 — 磁盘 — 网关 — 健康检查未就绪」（全新数据目录真值），窄屏 900px 条带消失、两数字回栏底，宽窄切换往返均恢复。`verify_openapi_contract.py` 未过（缺 `/v1/inbox/sync/gmail`，G6 cherry-pick 路由、openapi.yaml 在基线已缺、本线未动，留待 batch close 统一 `--write` 重生成）。
### 2026-12-04 · v1.0 控制台批合线（重建线）：A/B 15 项 + 301/302/303 cherry-pick + 批末关闭

- **来源**：v1.0 控制台批协调员线 `YHD-s3-console-v10`（基线 `2ae9707a`，批末关闭 `c4d5bbc6`）；主线亲自验证（期末报告 119 行 md5 `b29c7f81…`、JOURNAL 155 行、八组提交与指纹逐项核对、自跑测试/护栏/OpenAPI/截图）后 cherry-pick 入重建线 `jarvis-v1-rebuild`。八组提交（协调员线 → 重建线）：G7 `333c8f15` → `33c91c02`、G6 `c35e7cf3` → `71512683`、G1 `a50d1244` → `881dc1b1`、G2 `2f3a0de4` → `ced3bb57`、G3 `d92dd397` → `0d0b5965`、G5 `5db559e5` → `10f62977`、G4 `dde9c6fa` → `2293d48a`、G8 `0d1de538` → `c67cd3bf`；批末关闭两补修取源码差量另立提交 `edbc1f65`（经典叠加层四规则加 `body:not(.jf-on)` 限定 + Workbench theme 改 `useState`）。
- **变更**：仅源码 + stage 管线重建并 promote 到 `console/`（assets 全量换哈希名，文件数 64 不变）。18 项：A1 拖拽排序、A2 新建 Bot 去简报、A3 详情滑入、A4 审批中心（审计已 PRESENT）、A5 例行程序（审计已 PRESENT）、A6 常驻用量、A7 Vault、A8 电脑面板、A9 验证交付（审计已 PRESENT）、A10 共享话题 + 技能库、B11 每 Bot 模型、B12 无上限（审计已 PRESENT）、B13 playbook 共用（审计已 PRESENT）、B14 统一收件箱、B15 主机健康条、301 审批限额、302 自动选模型、303 中途接手。诚实边界见期末报告 §7（经典主题 Bot 栏空白有意保留、未来宽屏 Bot 切换入口待 Hughes 定、B11 详情面板接线与 B14 Gmail 调度接线为后续项等 10 条）。
- **签章**：随变更重签（64 文件，指纹 `6fb16df1b71446c39a7a6b0dd2a39f324cb853535626e27f0a6b8e86d31818ff`，原 `b44b61de04b89e7…`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。注：重建线重建指纹与协调员线批末关闭指纹逐字一致（确定性构建复核通过）。
- **验证**：主线自跑：过滤 pytest 82 项全过（协调员线 107.12s；重建线复跑见本条）；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py --write` 重生成后 PASS（726 paths，0 ghosts，0 missing；G8 条目所缺 `/v1/inbox/sync/gmail` 已随重生成入契约）；网关冒烟 + `scripts/smoke_release_ui.py` 三屏零 pageerror；终验两张关键截图（拖拽后 `20-drag-after.png`、宽屏活体条带 `21-wide-1280-future-live.png`）已逐像素目检。另注：900px 窄屏终验截图右上角 Future/Classic/中文三钮略有重叠，属外观小项，不阻塞。
### 2026-12-09 · 第二步先行 Wave 1 E0 · 桌面壳身份分流 + 移动端底栏导航

- **来源**：FULLMARKS 记分牌例外登记表 §B 族 3 的 5 项例外（`tests/desktop/test_client_split.py` 4 测 + `tests/test_brand_consistency.py::test_mobile_nav_points_at_butler`）——wb 控制台此前无桌面壳身份分流与底栏导航实现。
- **变更**：仅 console-src 源码 + stage 管线重建并 promote 到 `console/`（assets 全量换哈希名，文件数 64 不变；未动页逻辑的 chunk 仅 import 哈希串随主包联动改名，主题叠加层/PWA 文件逐字节一致）。新增 `console-src/src/lib/mode.ts`（detectClient / DESKTOP_SHELL_UA_TOKEN='JarvisDesktopShell/'，与后端 `src/desktop/native_window.py:135` 的 DESKTOP_UA_TOKEN 对齐；首屏写 html[data-client]/[data-mode]）、`lib/nav.ts`（MOBILE_NAV_KEYS 七项，管家首项、贾维斯第二项，'butler' 映射注册表页 id 'Butler'）、`lib/workspaceName.ts`（贾维斯入口跟可改名配置走，出厂默认贾维斯）、`components/DesktopDownloadLink.tsx`（下载链接指向 GitHub Releases 发布页）、`components/MobileNav.tsx`（底栏导航，指向管家页）；App.tsx 登录态标签改走 CLIENT_LABELS[detectClient()]、登录页下载入口改用组件、工作台挂载底栏；Workbench.tsx 壳 rail-bottom 加下载入口；styles.css 加下载入口分流（默认隐藏，仅 data-client='web' 且非手机放行）与底栏导航（仅 ≤720px 放行）。测试按新实现重写，断言意图不变。
- **签章**：随变更重签（64 文件，指纹 `b18dd636052153503eab0b507818b0038eecf29c5dc2e0ac03afd40b300f40d8`，原 `6fb16df1b71446c39a7a6b0dd2a39f324cb853535626e27f0a6b8e86d31818ff`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：目标 5 测全过（整两文件 11 passed）；`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` 728 路径 0 幽灵 / 0 缺失；Playwright 390px 与 1280px 截图目检（底栏导航在位、下载入口仅 web 可见）。证据见 `upgrade3-evidence/closing/rebuild/FULLMARKS-w1-e0-NOTES.md`。
### 2026-12-09 · FULLMARKS Step2-Early Wave 1 · E8 可观测收尾（健康栏七字段接线 + 死亡报告页）

- **来源**：FULLMARKS-STEP2-EARLY-PLAN.md §4 E8（分支 jarvis-w1-e8，基底 f38192b7）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/FULLMARKS-w1-e8-NOTES.md`。
- **变更**：仅 `console-src/` 源码，经 stage 管线重建并 promote 到 `console/`（内容级对账：去哈希名比对后仅 Workbench 与 SystemDiagnostics 两分块有差，其余 33 分块逐字一致；theme 目录逐字相同）——`HealthBar.tsx` 数据源接回 `GET /v1/system/health` 七字段（Phase 4 的 3c307555 曾把源码改成 `/v1/metrics`、dist 未动，致源码与已发 dist 背离；E8 按计划目标句与已发 dist 实态接回；另补 `-1.0` 哨兵值显 "—" 而非 `-1%`）；`SystemDiagnostics.tsx` 新增「最近死亡报告」区（读 `GET /v1/status` 的 `last_death_report`：进程/PID/死亡时间/死因/定位与置信度/报告编号/路径；无报告时诚实写「暂无死亡报告」+ 后端 reason；含「重新查询」按钮与原始 `/v1/status` DataView）+ `/v1/system/health` 原始 dump 作 Extra。后端零改动（七字段测量逻辑、`/v1/status` 采集逻辑均未动）。
- **签章**：随变更重签（64 文件，指纹 `c697fc6ce9fe24bf37c08e856c74983bf3bb7af0a8cd578bb3a065f965621f50`，原 `6fb16df1b71446c39a7a6b0dd2a39f324cb853535626e27f0a6b8e86d31818ff`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 64 不变。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS；`verify_openapi_contract.py` PASS（728 paths，0 ghosts，0 missing）；新锁测试 `tests/test_w1_e8_observability.py` 全过 + Phase 4 健康栏测试重钉后全过；`scripts/smoke_release_ui.py` 三屏零 pageerror；活体截图（健康条带 CPU/内存/磁盘/网关真值 + 系统状态页死亡报告区 ok 态）见 E8 工人笔记。

### 2026-12-09 · FULLMARKS Step2-Early E9：离席锁实现（R7-W1 附录 B 第 383 项）

- **来源**：FULLMARKS-STEP2-EARLY-PLAN.md 第 4 节 E9（R7 入场文件原文：闲置超时设置 + 锁屏 + 再认证；R6 包内无实现）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/FULLMARKS-w1-e9-NOTES.md`。
- **变更**：仅 `console-src/`——新增 `src/components/IdleLock.tsx`（全屏锁屏：密码 + 可选 TOTP 再认证、退出登录）；`src/auth.ts` 加 `getIdleLockStatus` / `lockNow` / `unlockSession` / `setIdleLockTimeout`；`src/App.tsx` 挂闲置计时（活动重置、5 秒 tick、30 秒服务端状态轮询、423 事件弹屏）；`src/api.ts` 遇 423 SESSION_LOCKED 派发 `jarvis:session-locked`；`src/pages/Settings.tsx` 加“离席锁”一节（超时下拉 + 立即锁定，机主专属）；`src/styles.css` 加 `.os-lock-*` 样式。经 stage 管线重建并 promote 到 `console/`（文件数 64 不变；全部 chunk 哈希随重建刷新，index 分块含 `idle-lock` / `os-lock` / `会话已锁定`，Settings 分块含“离席锁”）。后端变更（不在本节登记范围）：新增 `src/gateway/idle_lock.py`（闲置超时配置 + 锁屏端点 + 再认证流程）与 `policy.require_bearer_payload` 的 423 强制，见执行记录。
- **签章**：随变更重签（64 文件，指纹 `10bfd0f0c84cd34d23bf56e956c7c2fbe9d8f7ad6647b86a9295b2838859e701`，原 `6fb16df1b71446c39a7a6b0dd2a39f324cb853535626e27f0a6b8e86d31818ff`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。
- **验证**：`check_frontend_guardrails.py all --strict` 五项全 PASS（见执行记录）；`verify_openapi_contract.py` PASS（732 paths，0 ghosts，0 missing；新增 4 条 `/v1/auth/*` 闲置锁路由）；新测试 `tests/test_idle_lock.py` 12 项全过；Playwright 本地锁屏流程见执行记录。

### 2026-12-09 · FULLMARKS Step2-Early Wave 1 合线收口 · E0+E1+E8+E9+E25 五支统一重建 + 重签

- **来源**：Wave 1 期末报告（五项完工 + E23 时钟观察）；合线协调员在 E8 合并处理 dist 冲突时被系统执行风险检查拦截停手，主线按 Hughes 2026-12-01 执行风险默认同意口径接手合线（已验证的自家合线工作，不涉花钱/合同/支付）。执行记录在仓库外 `upgrade3-evidence/closing/rebuild/FULLMARKS-W1-MERGE-JOURNAL.md` §五。
- **变更**：工作克隆 `YHD-s3-step2-wave1` 先合重建线 `4bb92a06`，再按序合 E0（`ec1970e0`）、E1（`0fb1c711`）、E8（`7f3897a5`）、E25（`645581e9`）、E9（`6e65d091`）；E8/E9 的 `console/` dist 冲突（136 条哈希名构建产物）不手工合，全部从合线中移除；`console-src/` 冲突手工并集合并（App.tsx：E0 移动端底栏导航 + E9 离席锁计时与锁屏同在；styles.css：E0 下载入口/底栏样式 + E9 锁屏样式同在；FRONTEND-CANON.md §4：E0/E8/E9 条目按合线顺序并存）。随后 `stage.mjs` 从已合线源码统一重建 + rsync promote（排除 console-contract.json）+ build_stamp 重签一次；`console/console-contract.json` 在 E8 合线中被 git rm 后从 `0fb1c711`（E0 指纹版）恢复再重签。
- **签章**：随变更重签（64 文件，指纹 `f454f558700801539843f76fd2773d775989b219b6a041a9d70e2dbc4a5224ae`，原 `b18dd636052153503eab0b507818b0038eecf29c5dc2e0ac03afd40b300f40d8`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。四线各自指纹（E0 `b18dd636…`、E8 `c697fc6c…`、E9 `10bfd0f0…`、E1 `aa6bc916…`）随统一重建作废，以本次实测为准。
- **验证**：主线合线后复核（护栏/OpenAPI/目标测试/回归/CLIENT_MODES 试验结果见合线期末报告）。

### 2026-12-09 · FULLMARKS Step2 Wave 2 收口 · P1-7 搜索直连后端 q 参数 + 统一重签

- **来源**：Wave 2 协调员收口（前端线 P1-7 留的“待后端合线后改直连”；后端线 P1-7 `GET /v1/workbench/bots?q=` 已合线，见后端 fixup 938e3401 后的 OpenAPI 733）。
- **变更**：仅 `console-src/src/pages/Workbench.tsx`（6 行）：`loadBots` 按 `qRef` 带 `?q=` 查询（空查询走全量）；搜索框输入防抖 300ms 后重查；`visible` 本地二次过滤补简介（brief）匹配。stage 管线重建 + rsync promote（排除 console-contract.json）+ build_stamp 重签；内容级对账：除 Workbench 分块与其 import 链外其余分块逐字一致，仅哈希名随主包联动改名。
- **签章**：随变更重签（62 文件，指纹 `bf1690a6dcc4911c7efd74870d265eb8e8e814623a2774cce81d53be4ea4a053`，原 `6ae64a5bf538204f68ff6522d89bc0e9e85f74bd8c6a80f9d2427a6c6e63ea75`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 62 不变。
- **验证**：`tsc --noEmit` 过；`npm test` 6/6 过；`check_frontend_guardrails.py all` 五项全 PASS（含指纹独立重算）；`verify_openapi_contract.py` PASS（733 paths，0 ghosts，0 missing）。

### 2026-12-09 · FULLMARKS Step2 Wave 2 收口二 · 设置用量 405 修复 + 统一重签

- **来源**：Wave 2 协调员收口复核发现——前端线 P1-9 总览用量块与用量节调 `GET /v1/a2a/usage/caps`，该路径只有 POST（另有 `GET /usage/caps/{bot_id}`），裸 GET 得 405；工人回报误记为“后端端点状态，前端如实渲染”。
- **变更**：仅 `console-src/src/pages/Settings.tsx`：用量两处改走聚合端点 `GET /v1/system/settings` 的 `usage` 节（后端线 P1-9 已合线）。stage 管线重建 + rsync promote（排除 console-contract.json）+ build_stamp 重签。
- **签章**：随变更重签（62 文件，指纹 `c836a6114db4036e69569332e95f21b84499d55557ca20c733cd50aafc937103`，原 `bf1690a6dcc4911c7efd74870d265eb8e8e814623a2774cce81d53be4ea4a053`），`api_contract=1`、`frontend_version=0.6.0-a3` 沿用。文件数 62 不变。
- **验证**：`tsc --noEmit` 过；`npm test` 6/6 过；`check_frontend_guardrails.py all` 五项全 PASS（含指纹独立重算）；`verify_openapi_contract.py` PASS（733 paths，0 ghosts，0 missing）。用量块 405 消除待最终验收实跑复核（见 Wave 2 期末报告）。
