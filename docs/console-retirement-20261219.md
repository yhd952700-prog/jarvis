# console / console-src 退役登记（2026-12-19，第四批片D）

基线 integration `8ddaf0ed`，分支 `fe4/console-retire`（sparse worktree）。
正典口径见 `FRONTEND-CANON.md` §0：**ui2 为唯一前端权威**
（`ui2-clean/` 作者源 → `ui2-workbench/` 同步副本 + `frontend/`
islands 组件/构建层，双引擎 Node 构建链唯一构建权威、adapter/store
业务状态唯一）；`console/` + `console-src/` 为旧驾驶舱回滚面。
禁补丁双写：本批只做登记 + 可安全执行的改指，不新增第二通道。

## 计数（基线实测）

| 对象 | 跟踪文件 | 说明 |
|---|---|---|
| `console-src/` | 106 | 旧源码（React+TS+Vite，含 theme 唯一源、public PWA 资产） |
| `console/` | 69 | 旧 dist（含 console-contract.json 签章、theme 生成副本） |
| 树外引用文件 | 189 | `git grep -E 'console-src\|console_static\|console_contract\|console-contract\|"/console\|console/index\|console/theme\|console/assets'`（排除两树本身） |

引用面分布：tests 46、docs 32、w4-tools 28（历史一次性工具）、
scripts 27、src 26、release-lock 8、packaging 8、design 2、
.github 2、根文件 7（Dockerfile、Install-Jarvis.ps1、pyproject.toml、
.gitignore、.dockerignore、README.md、FRONTEND-CANON.md）、
installer 1、oss-ecosystem 1、openapi.yaml 1。

防撞：主树（integration worktree）他线已在途删除 `console/` 全部
69 文件（未提交）；本批不碰、不重复。`console-src/` 删除与引用面
清理按下方串行顺序交治理线。

## /console 旧前缀处置（定版）

- 现行：根路径与未知非 API 路径 ui2 优先、旧 console 资产其次；
  `/console/*` 恒旧包；`/ui2` 别名不变；`JARVIS_DEFAULT_ENTRY=console`
  为回滚开关（`src/gateway/console_static.py`）。
- 本批加观察：`/console/*` 命中计数 `app.state.legacy_console_hits`
  + 进程内一次警告日志。删除批前置门 = 观察归零（或 Hughes 裁定
  不等归零）。
- 删除批：`/console/*` 改诚实 404 或 308 到根路径（删除批裁定二选一，
  不留第二前端）；根路径旧资产回落、回滚开关、`JARVIS_CONSOLE_DIST`
  同批移除；API 前缀保留集不变。

## 全引用面逐项处置

处置类：**已改指**（本批执行）/ **删**（删除批，十查证据齐才删）/
**保留**（写明理由，删除批复核）。

### 网关与运行时（src 26）

| 引用 | 处置 | 理由/顺序 |
|---|---|---|
| `gateway/console_static.py` 旧包服务、`/console` 前缀、回滚开关、根资产回落 | 保留→删 | 回滚面本体；观察计数本批已加；删除批移除旧候选，只留 ui2 |
| `gateway/main.py` mount_console、console_fallback 重派、boot 诊断字段 | 保留→改指 | 删除批改 mount 语义为 ui2-only，诊断字段改 ui2_dir 为主 |
| `gateway/__main__.py`、`gateway/contract.py`、`gateway/idle_lock.py`、`gateway/owner_entries.py`、`gateway/view_as.py`、`api/knowledge_api.py`、`avatar_state/presentation.py` | 保留（注释/契约说明） | 多为历史说明；删除批逐处改 ui2 口径或删句，不影响运行 |
| `desktop/app.py` 打开根路径（已 ui2）、pet 可见性联动 | 保留 | 已改指完成（`_console_url` 返回根路径）；命名 console_* 为内部名，删除批可改名非必须 |
| `desktop/diagnostics.py` 必备清单、key_files、console_assets_missing 检查、`_console_dist_dir` | **已改指**（ui2 入 installed 必备 + key_files.ui2_index）→删旧项 | 安装必备四处同步清单删除批原子移除 console 项（见打包节） |
| `desktop/about.py` 构建时间回落 | **已改指** ui2 优先、console 回落 | 删除批删回落 |
| `desktop/native_window.py`、`desktop/auto_login.py` 会话键与 console-src auth.ts 对齐注释 | 保留→删 | 键名是跨端契约：删除批前须核 ui2 会话键同名同形，证据齐才删注释口径 |
| `desktop/window_icon.py` splash 吉祥物 PNG 候选 console/console-src | 保留→改指（串行） | ui2 图标与原图字节不同（icon-512 142K vs companion 82K），换图属视觉变更；串行项：吉祥物原图迁入 `src/desktop/assets/` 或 ui2 资产后改指，目检确认 |
| `desktop/pet.py` / `pet_window.py` console_should_pop、打开操作台回调 | 保留 | 行为已指根路径 ui2；底图资产在 `src/desktop/assets/pet/` 不依赖 console 树（仅注释提及来源） |
| `desktop/repair.py` console_dir_default、资产重展开 | 保留→改指 | 删除批改指 ui2-workbench 资产校验/重展开 |
| `desktop/__init__.py` CONSOLE_DIST 常量 | 保留→删 | 删除批与 diagnostics/repair 同批 |
| `twa/status.py` PWA 就绪度读 console | **已改指** ui2 优先、console 回落、标注 source | ui2 manifest 实测满足 512 any+maskable；删除批删回落 |
| `selfmod/commands.py`、`selfmod/gates.py`（FRONTEND_PREFIX、G6 stage 构建门）、`gateway/selfmod.py`（PHASE1_ROOT 等路径白名单） | 保留→改指/删（串行） | 自改前端门禁指向旧树：删树前移除会放行无门禁自改；串行顺序在删树同批改指 frontend/ui2 或关闭前端自改面，须治理线裁定 |
| `selfupgrade/gates.py` 前端门禁读 console-src、`manifest.py` 版本断言读 console-src/package.json、`staging.py` node_modules 暂存 | 保留→改指/删（串行） | 同上：版本真相源须先迁（pyproject/frontend package.json）再删 |
| `upgrade/console_contract.py` + `manager.py` + `selfcheck.py` 签章校验、console 严格清理 | 保留→删/改指（串行） | 升级契约锚定 console 指纹：删除批须先定 ui2 指纹/契约替代或明确退役该门，旧包升级兼容（外部兼容查）未证前不删 |
| `security/egress_registry.py` console-src 页面出站登记 | 保留→删 | 删树同批移除登记行；先删登记会漏出站审计 |
| `observability/*` console/ 提及（2 文件） | 保留 | 指标/日志命名，删除批复核是否改名 |

### 打包与安装（packaging 8 + installer 1 + 根文件）

| 引用 | 处置 | 理由/顺序 |
|---|---|---|
| `packaging/stage_payload.py` 复制 console 入包、签章、CANONICAL_CONSOLE_DIST、必备清单含 console+ui2 | 保留→删（串行） | ui2 已随包（copy_ui2_workbench + 必备项）；删 console 入包须与 NSI/PS1/diagnostics 四处必备清单原子同步 + 安装版冒烟 |
| `packaging/build_windows_installer.ps1` 默认 console 原样入包、-BuildFrontendFromSource 重建 console-src、requiredEntries（ui2 为主、无 console 项） | 保留→删 | requiredEntries 已 ui2 化；删除批删 console 段与重建开关 |
| `packaging/build_console.py`、`console_provenance.py`、`brand_guard.py`、`build_release.py`、`make_release.py`、`TOOLCHAIN.md` | 保留→删 | 旧构建/来源/品牌守卫；删除批随 stage_payload 同批 |
| `installer/jarvis-setup.nsi` 装后核 console+ui2、旧目录识别、卸载守卫标志含 console/index.html | 保留→改指（串行） | 卸载守卫/旧目录识别是外部兼容面：老安装目录只有 console 标志时仍须识别；删除批改标志集时保留旧标志识别或裁定放弃 |
| `Install-Jarvis.ps1` 必备清单（与 diagnostics 逐项一致） | 保留→删旧项 | 四处同步原子批 |
| `Dockerfile` Node 阶段构建 console-src → console | 保留→改指（串行） | 容器镜像当前靠旧包服务根回落；删除批改 COPY ui2-workbench（无需 Node 阶段）并实测镜像冷启 |
| `.gitignore` / `.dockerignore` console-next、console-src/node_modules | 保留→删 | 删树同批 |
| `pyproject.toml` console_static 注释 | 保留 | 注释，删除批顺改 |

### CI（.github 2）

| 引用 | 处置 | 理由 |
|---|---|---|
| `ci.yml` 注释：网关服务跟踪 console dist、console-readability job 构建 console-next | 保留→删/改指 | 删除批改单端口测试 fixture 为 ui2-only，readability job 退役或改 ui2 |
| `first-run-e2e.yml` 构建 console-src 并 promote 覆盖 console/ | 保留→改指（串行） | 首启 e2e 当前验旧包；删除批前须先把 e2e 改验 ui2 默认入口并跑绿，否则删树即失首启覆盖 |

### 测试（46）与脚本（27）

- 旧包专属测试（dist 契约、theme 源、invariants、request drift、
  oldconsole picker 两件、upgrade console contract 等）：**保留→删**，
  删除批同批删或改 ui2 断言；删前逐个确认其守的契约已由 ui2 测试
  覆盖（如 test_frontend_five_islands、ui2 单源守卫）。
- 混合测试（single_port、installer 必备/生命周期、release 复现、
  freeze payload、selfmod/selfupgrade、egress、brand 等）：
  **保留→改指**，删除批逐处去 console 断言、保 ui2 断言。
- `scripts/check_frontend_guardrails.py`、`resign_console.py`、
  `verify_no_os_console.py`、acceptance console 两件、
  `ops/audit_console_readability.py`、release freeze/preflight、
  self_improve collectors：**保留→删/改指**，随护栏退役同批；
  `verify_no_os_console.py` 守的是 os 世代禁重现，与本退役无关，
  **保留**并在删除批复核其扫描面不误伤 ui2。
- docs 32 + w4-tools 28 + design 2 + release-lock 8 + oss-ecosystem 1：
  历史/冻结记录，**保留**（不改写历史）；release-lock 为冻结快照，
  不随退役改动。openapi.yaml 1 处为描述文本，删除批顺改。

## 删除十查证据状态（删树前置门）

| 查项 | 状态 | 证据/缺口 |
|---|---|---|
| 动态路由 | 未齐 | `/console` 观察计数本批刚落地，归零证据待观察期 |
| 注册/反射 | 部分 | src 引用面已全清单；动态 import console_static 两处（main、twa）已定位 |
| 配置 | 未齐 | `JARVIS_CONSOLE_DIST`/`JARVIS_DEFAULT_ENTRY` env 仍有效，删除批同批移除并查部署配置 |
| 插件/事件 | 部分 | selfmod 路径白名单、egress 登记已定位；插件面未专项扫 |
| CSS 类/主题 | 未齐 | theme 唯一源在 console-src/theme，ui2 不依赖（ui2 单 style）；旧主题 overlay 随删树退役，须确认无 ui2 引用 theme 文件 |
| 构建 | 未齐 | Dockerfile/PS1/first-run-e2e 仍构建旧树，改指未执行 |
| 外部兼容 | 未齐 | NSI 旧目录/卸载守卫、升级签章契约、老安装包升级路径未裁定 |
| Worker/定时 | 部分 | sw.js 随旧包；ui2 自带 sw.js（/ui2 作用域）；根作用域旧 SW 注销策略删除批定 |
| 测试/打包 | 未齐 | 46 测试 + 四处必备清单未同步删改 |
| 回滚 | 已备 | git 历史 + `JARVIS_DEFAULT_ENTRY=console` 开关存续至删除批；删树提交可 revert |

结论：**证据不齐，本批不删树**（且 console/ 删除已由主树他线在途
执行，不重复）。删除交治理线按串行顺序执行。

## 串行顺序（交治理线）

1. 主树他线 `console/` 69 文件删除落定并合并（本批不重复）；合并后
   网关根回落自动只剩 ui2，`/console` 诚实 404，观察计数继续。
2. 观察期：`legacy_console_hits` 归零或 Hughes 裁定不等归零；
   `JARVIS_DEFAULT_ENTRY=console` 使用面清零确认。
3. 打包同步批：stage_payload/PS1/NSI/Install-Jarvis/diagnostics
   四处必备清单原子去 console 项 + Dockerfile 改 ui2 + 安装版冒烟
   （冷启根路径 ui2、/ui2、卸载守卫旧标志识别）。
4. 升级契约批：console_contract 签章门改 ui2 指纹或退役裁定 +
   老包升级兼容实测。
5. 自改/自升批：selfmod/selfupgrade 前端门禁与版本真相源改指
   frontend/ui2 或关闭前端自改面（治理裁定）。
6. CI/测试批：first-run-e2e 改验 ui2 并跑绿；46 测试逐个删/改指；
   guardrails/resign/readability 退役。
7. 资产批：window_icon 吉祥物原图迁 `src/desktop/assets/` 并目检；
   native_window/auto_login 会话键与 ui2 对齐证据。
8. 删树批：`console-src/` 106 文件整删 + 残余引用清零
   （git grep 复扫 0 命中，历史 docs/release-lock 除外）+
   FRONTEND-CANON §1–§3 旧护栏退役 + 全量相关测试。

## 本批已执行（可安全项）

- `FRONTEND-CANON.md` §0 正典登记（ui2 唯一权威、/console 处置）。
- `gateway/console_static.py`：`/console` 观察计数 + 一次警告。
- `desktop/about.py`：构建时间 ui2 优先。
- `desktop/diagnostics.py`：installed 必备加 ui2、key_files 加 ui2_index。
- `twa/status.py`：PWA 就绪度 ui2 优先并标注 source。
- 本登记文件。未动固定名/staging/releases/latest，未正式发布，
  enterprise/ 未碰，未删任何文件。

## 第五批片C 推进（基线 590cb665，分支 fe5/console-global-20261219）

防撞复核：主树他线 `console/` 69 文件删除仍未落定（主树脏态
2055 处，本线不碰不重复）；在途治理分支（b15/fe-cascade/merge2/
shardA/C/D）均非 console 删除线，无双改。删除十查证据仍不齐，
**本批不删树**，只推进可独立执行的步与证据。

| 步 | 状态 | 本批推进 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | 未落定（他线在途） | 不重复；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面补齐 | 根路径旧资产回落此前不计数（删除门盲区）：新增 `legacy_console_root_hits` 分开计数 + `legacy_console_observation(app)` 双计数唯一读法，mount 时初始化；删除门 = 双归零或 Hughes 裁定 |
| 3 打包同步 | 门槛登记，未执行 | 四处必备清单原子批 + Dockerfile 改 ui2 + Windows 安装冒烟须串行同批，证据（安装版冷启/卸载守卫）未齐不硬删，交治理串行 |
| 4 升级契约 | 门槛登记，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核 | selfmod/selfupgrade 6 文件仍指 console-src（commands/gates/gateway-selfmod/selfupgrade gates/manifest/staging）；版本真相源迁移与前端自改面去留须治理裁定，串行同批改指 |
| 6 CI/测试 | 门槛登记，未执行 | first-run-e2e 改验 ui2 跑绿为前置，46 测试逐个删/改指随删除批；本批新增守卫 2 项（根回落计数、吉祥物去 console 依赖） |
| 7 资产 | **已执行** | 吉祥物原图字节一致迁 `src/desktop/assets/jarvis-soft-companion.png`（82,958B，md5 4e6cf1c0 与 console/console-src 两处原图一致，src 整树随包）；window_icon 候选只指新址，console 引用清零。会话键证据：ui2 作者源不读 `jarvis.session`（零账号 local-session，desktop/app.py 已注释），native_window/auto_login 注释改历史契约口径，注入路径保留供回滚、删除批随旧包移除 |
| 8 删树 | 未执行 | 前置 1–7 未齐，证据不齐不硬删 |

十查证据更新（本批实测）：CSS/主题——ui2-clean + frontend/src 对
console theme 引用 0 命中（旧主题 overlay 随删树退役，无 ui2 依赖）；
插件——src/plugins、src/integrations 对 console 引用 0；配置——
`JARVIS_CONSOLE_DIST`/`JARVIS_DEFAULT_ENTRY` 引用面 17 文件
（src 5、scripts 11、packaging 1）删除批同批移除并查部署配置；
Worker——ui2-workbench 自带 sw.js（/ui2 作用域），根作用域旧 SW
注销策略删除批定；其余查项状态不变（动态路由观察中、外部兼容/
构建/测试打包未齐、回滚已备）。

## 第六批片C 核查（基线 6e64d032，分支 fe6/adapter-console-20261219）

防撞：治理线在途（gov-b15/fe-cascade/merge2/shardA/C/D worktree
在位），本批只做不双改的可执行核查 + 引用清零守卫，冲突面登记
交治理串行；未改 packaging/src/CI 逻辑，未删树。

实测计数（`git grep HEAD`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 191
（第四批登记 189，+2 为后续新增引用面）、tests 引用 47、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 32 文件。
integration 已前进至 b846ac03，console/ 仍 69 跟踪未删。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 基线与 integration b846ac03 均仍跟踪 69 文件；主树（YHD-fwire-merge）console/ 全量删除仍为未提交脏态，他线在途，本批不重复、不代提交 |
| 3 打包同步 | 门槛未齐，未执行 | packaging 仍含 console 面（stage_payload/build_windows_installer.ps1/build_console/console_provenance/brand_guard/build_release/make_release 等）+ installer/jarvis-setup.nsi + Install-Jarvis.ps1 + Dockerfile + diagnostics 必备清单；四处原子批 + Windows 安装冒烟须治理串行同批，单改任一处即清单不一致，不硬改 |
| 4 升级契约 | 门槛未齐，未执行 | src/upgrade/console_contract.py + manager/selfcheck + tests/test_upgrade_console_contract.py 仍在位；签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | selfmod/selfupgrade 仍 6 文件指 console-src（selfmod/commands、selfmod/gates、gateway/selfmod、selfupgrade/gates、manifest、staging）；版本真相源迁移与前端自改面去留须治理裁定，串行同批改指 |
| 6 CI/测试 | 前置未齐，未执行 | .github 仍 3 workflow 引 console（ci.yml、deployed-stack-verification.yml、first-run-e2e.yml，后者仍构建 console-src 并 promote 覆盖 console/）；tests 引用 47 文件。first-run-e2e 改验 ui2 跑绿为前置，交治理串行；本批新增引用清零守卫 1 项（见步8） |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。已清零面本批加守卫锁：ui2-clean 作者源 + frontend/src islands 对 console-src/console/theme/console/assets/console/index 零引用、src/plugins + src/integrations 对 console 零引用（test_console_retirement_repoint.py::test_step8_zero_reference_surfaces_stay_zero），回潮即红 |

十查状态不变：动态路由观察中（legacy_console_observation 双计数
在位）、配置 env 32 文件待删除批同批移除、构建/外部兼容/测试打包
未齐、CSS 主题与插件面已清零并守卫、回滚已备。

## 第八批片C 核查（基线 c3e8675e，分支 fe8/console-20261219）

防撞实测：治理线在途 worktree 五处——`governance/merge-20261219c`
125673ba（YHD-gov-merge2，相对基线 ahead 43 / behind 57）、
`governance/fe-cascade-20261219` 2f01a6d2、`governance/b15-exec-loop-20261219`
d42ec1a9、`governance/fe-important-20261219` 0df0168a、
`governance/b01020309-20261219` bf22ffc8。其已提交 diff 触及
`packaging/stage_payload.py`、`src/gateway/selfmod.py`、console 主题/
签章面（步3/5 冲突面），但不触本批三文件（`console_static.py`、
本登记、`test_console_retirement_repoint.py`）；本批只执行不双改项，
步3/4/5/6 执行面继续交治理串行。主树 YHD-fwire-merge（integration
c3e8675e）console/ 69 文件删除仍为未提交脏态（另 console-src
tokens.css 一处已暂存修改），步1 未落定，不重复、不代提交。

实测计数（`git grep c3e8675e`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第六批 191，-1）、tests 引用 47、src 引用 24、.github 引用 3、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 32 文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，盲区已修 | 三盲区修复：①回滚模式（或 ui2 缺失回落）深链外壳此前不计数，现经唯一计数点 `_count_root_console_hit` 计入 root_fallback_hits；②双包缺失时计数器此前不初始化（未观察与归零不可分），现挂载无条件初始化，/console/* 诚实 404 仍计数；③observation 新增 `configured_entry`（配置意图）与 `default_entry`（实际生效）分开，步2 回滚开关使用面清零看前者。删除门仍 = 双归零或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，未执行逻辑 | 治理 diff 触 stage_payload，不双改。本批加四处同步守卫 `test_step3_packaging_required_entries_stay_in_sync`：diagnostics/Install-Jarvis.ps1/NSI/stage_payload 四处当前同含 ui2+console 入口，删除批四处原子去 console 项并同批更新守卫，单处先删/漏删即红。四处原子批 + Dockerfile 改 ui2 + Windows 安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | .github 3 workflow 仍引 console（first-run-e2e 仍构建 console-src 并 promote）；tests 引用 47。first-run-e2e 改验 ui2 跑绿为前置，交治理串行 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫扩面：ui2-clean 全树、frontend 全树（生成物除外）、src/twa、ui2-workbench 入口对 console-src/console/theme/console/assets/console/index 零引用（实测清零后锁），插件/集成面不变 |

十查状态：动态路由观察中（双计数 + configured_entry 在位，归零
证据待观察期）、注册/反射部分、配置 env 32 文件待删除批同批移除、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐、
外部兼容未齐、Worker 部分（根 SW 注销策略删除批定）、测试/打包
未齐（四处同步守卫已锁）、回滚已备。证据不齐，本批不删树。

## 第九批片B 核查（基线 1d28958b，分支 fe9/console-20261219）

防撞实测：治理 `governance/merge-20261219c` 125673ba 在途，其相对
基线 diff 触 console 主题/签章、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`src/gateway/main.py` 等步1/3/5 面，不触
本批四文件（`Dockerfile`、`src/gateway/console_static.py`、本登记、
`tests/test_console_retirement_repoint.py`，逐文件 diff 核实为空）。
主树 YHD-fwire-merge（integration 1d28958b）console/ 69 文件删除仍为
未提交脏态（另 console-src tokens.css 一处已暂存修改），步1 未落定，
不重复、不代提交；注意治理 diff 改 console/theme 与签章，步1 落定
合并时该面须语义处置。

实测计数（`git grep 1d28958b`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第八批同口径 190，不增）、tests 引用 47、src 引用 24、.github
引用 3、`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件
（第八批 32，+1）。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，盲区再修 | observation 新增 `legacy_bundle_present`（区分旧包在位无人访问与旧包缺失致根回落不可能——后者双归零不证明无人依赖）与 `console_dist_configured`（挂载时 `JARVIS_CONSOLE_DIST` 显式配置布尔，删除批清配置面核销用）；删除门仍 = 双归零（旧包在位前提）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，部分执行 | 新盲区：Dockerfile 此前只带旧 console、不带 ui2-workbench，容器根入口只能回落旧包、/ui2 不挂载。本批加 `COPY --chown=app:app ui2-workbench/ ./ui2-workbench/`（静态树无需 Node 阶段，.dockerignore 不拦），tripwire 守卫扩至 Dockerfile 双面；旧 console Node 阶段与四处必备清单原子批 + 镜像/安装冒烟仍交治理串行，单删任一面即红 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | .github 3 workflow 仍引 console（first-run-e2e 仍构建 console-src 并 promote 覆盖 console/）；tests 引用 47。first-run-e2e 改验 ui2 跑绿为前置，交治理串行 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫扩面：ui2-workbench 全树（sw/manifest/rig）、src/observability、sidecar/src（双引擎侧车）实测清零后锁 |

十查状态：动态路由观察中（双计数 + configured_entry +
legacy_bundle_present + console_dist_configured 在位，归零证据待
观察期）、注册/反射部分、配置 env 33 文件待删除批同批移除、插件/
事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐（Dockerfile
已带 ui2，旧 Node 阶段待删除批）、外部兼容未齐、Worker 部分（根 SW
注销策略删除批定）、测试/打包未齐（四处同步 + Dockerfile tripwire
已锁）、回滚已备。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第十批片C 核查（基线 c4ce2b00，分支 fe10/console-20261219）

防撞实测：治理 `governance/merge-20261219c` 已前进至 487cd1d7
（相对基线 ahead 44 / behind 86），其 diff 触 console 主题/签章、
console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`src/gateway/main.py` 等步1/3/5 面，
不触本批三文件（`src/gateway/console_static.py`、本登记、
`tests/test_console_retirement_repoint.py`，逐文件 diff 核实为空，
docker-compose/.github/.dockerignore 亦未触）。主树
YHD-fwire-merge（integration c4ce2b00）脏态 2257 处、
`console/` 69 文件删除仍未提交（另 console-src tokens.css 一处
已暂存修改），步1 未落定，不重复、不代提交；治理 diff 改
console/theme 与签章，步1 落定合并时该面须语义处置（同第九批）。

实测计数（`git grep c4ce2b00`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第九批同口径 190，不增）、tests 引用 47、src 引用 24、
.github 引用 2（同口径；含 console 字样 workflow 3 件）、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，盲区再修 | observation 新增 `observation_started_at`（观察窗起点 epoch 秒，首次挂载落定、重挂载与计数同寿命不重置）：两计数进程内重置，此前双归零无窗长可读，刚重启一分钟与观察一整月不可分。删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，tripwire 扩面 | 部署配置面实测：根 docker-compose*.yml/Dockerfile/Install-Jarvis.ps1 无人设 `JARVIS_DEFAULT_ENTRY=console`；显式 `JARVIS_CONSOLE_DIST` 只剩 docker-compose.prod.yml 一处（=/app/console，删除批同批移除）。新增守卫锁此面 + .dockerignore 不得拦 ui2-workbench（护第九批 Dockerfile COPY ui2 面）。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，守卫扩面 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（后者仍构建旧树 promote，改验 ui2 跑绿为前置）；新增回潮守卫锁期望集，只许缩不许涨。tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变（第九批扩面在位） |

十查状态：动态路由观察中（双计数 + configured_entry +
legacy_bundle_present + console_dist_configured +
observation_started_at 在位，归零证据待观察期）、注册/反射部分、
配置 env 33 文件待删除批同批移除（部署显式指旧包面已 tripwire
锁定为 1 处）、插件/事件部分（插件面清零守卫）、CSS 主题清零
守卫、构建未齐（Dockerfile 已带 ui2，旧 Node 阶段待删除批）、
外部兼容未齐、Worker 部分（根 SW 注销策略删除批定）、测试/打包
未齐（四处同步 + Dockerfile/部署配置/CI tripwire 已锁）、回滚
已备。证据不齐，本批不删树。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。

## 第十一批片C 核查（基线 6d9b1e97，分支 fe11/console-20261219）

防撞实测：治理 `governance/merge-20261219c` 487cd1d7（相对基线
ahead 44 / behind 103）及其余治理在途分支、global8 四分支
（merge 628dedb2 / audit / candidates / frontend）、fe11 他两片
（buttons / trash-purge，均仍在基线）逐文件 diff 核实：均不触
本批三文件（`src/gateway/startup.py`、本登记、
`tests/test_console_retirement_repoint.py`）；治理 diff 触
`src/gateway/main.py`、console 主题/签章、stage_payload、
selfmod 等步1/3/5 面，不双改。主树 YHD-fwire-merge
（integration 6d9b1e97）脏态 2273 处、`console/` 69 文件删除
仍为未暂存脏态（另 console-src tokens.css 一处已暂存修改），
步1 未落定，不重复、不代提交；治理 diff 改 console/theme 与
签章，步1 落定合并时该面须语义处置（同第九/十批）。

实测计数（`git grep 6d9b1e97`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第十批同口径 190，不增）、tests 引用 47、src 引用 24、
.github 引用 2、scripts 27、packaging 8、docs 35、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面接通 | 新盲区：`legacy_console_observation` 此前只有测试与文档在读、无任何生产读者，双归零删除门在实机无从核销（health/startup 只露 default_entry）。本批在回环-only 的 `GET /v1/startup` 加法字段暴露同一唯一读法（不新增端点、不进公开 health 面、计数不另造真相）；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，未执行 | stage_payload/NSI/PS1/diagnostics 四处必备清单 + Dockerfile 双面 + 部署配置 tripwire（第十批）均在位；四处原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变，本批 sparse 补齐 ui2-clean/ui2-workbench/sidecar 后全量复跑通过 |

十查状态：动态路由观察中（双计数 + configured_entry +
legacy_bundle_present + console_dist_configured +
observation_started_at 在位，且经 /v1/startup 回环面可核销，
归零证据待观察期）、注册/反射部分、配置 env 33 文件待删除批
同批移除（部署显式指旧包面 tripwire 锁定 1 处）、插件/事件
部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批）、外部兼容未齐、
Worker 部分（根 SW 注销策略删除批定）、测试/打包未齐（四处
同步 + Dockerfile/部署配置/CI tripwire 已锁）、回滚已备。
证据不齐，本批不删树。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。

## 第十二批片B 核查（基线 836e2ff3，分支 fe12/console-20261219）

防撞实测：治理 `governance/merge-20261219c` 487cd1d7 在途（相对
基线 ahead 44 / behind 127），其 diff 触 console 主题/签章、
console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py` 等步1/3/5 面，逐文件核实不触本批四文件
（`src/gateway/console_static.py`、`src/gateway/startup.py`、本登记、
`tests/test_console_retirement_repoint.py`）；fe12 他两片
（buttons / visual-audit）仍在基线无 diff。主树 YHD-fwire-merge
（integration 836e2ff3）脏态 2290 处、`console/` 69 文件删除仍为
未暂存脏态（另 console-src tokens.css 一处已暂存修改），步1
未落定，不重复、不代提交；治理 diff 改 console/theme 与签章，
步1 落定合并时该面须语义处置（同第九至十一批）。

实测计数（`git grep 836e2ff3`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 191
（第十一批登记 190，+1 为第十一批观察暴露在
`src/gateway/startup.py` 直 import 旧包服务模块所增）、tests 引用
47、src 引用 25、.github 引用 2、scripts 27、packaging 8、
docs 35、`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。
本批收回该 +1（见步2），落盘后树外 190、src 24，不增。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面去引用回潮 | 新缺口：第十一批 `/v1/startup` 暴露观察读数靠直 import 旧包服务模块，退役观察面本身反增树外引用（190→191）。本批改挂载时注册 `app.state.legacy_console_observation_provider`（同 console_fallback 先例），startup 经 provider 读同一唯一读法、零旧包模块引用，树外收回 190；未挂载如实 `None`（与已观察双归零可分，不编造零读数）。删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，tripwire 扩面 | 部署配置守卫扩至 Jarvis.bat / Makefile 与 docker-compose*.yaml 后缀（实测清零后锁：无人设回滚、显式指旧包仍只 docker-compose.prod.yml 一处）；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，守卫扩面 | CI 回潮守卫此前只扫 workflows/*.yml 且只认 console-src 一针：composite action（.github/actions）、.yaml workflow、新设 JARVIS_CONSOLE_DIST/console-next 均漏检。本批扩至 .github 全树 yml/yaml + 四针（console-src/console-next/两 env 名），期望集仍恰 ci.yml + first-run-e2e.yml（后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫扩严格面：sidecar 全树（不止 src）+ src/kernels + src/common 实测清零后锁，针含 console_static 与两 env 名（双引擎/内核层回指旧树即红） |

十查状态：动态路由观察中（双计数 + configured_entry +
legacy_bundle_present + console_dist_configured +
observation_started_at 在位，经 /v1/startup 回环面可核销且该面
不再反增引用，归零证据待观察期）、注册/反射部分、配置 env 33
文件待删除批同批移除（部署显式指旧包面 tripwire 锁定 1 处，
启动器/构建入口已纳入）、插件/事件部分（插件面清零守卫）、
CSS 主题清零守卫、构建未齐（Dockerfile 已带 ui2，旧 Node 阶段
待删除批）、外部兼容未齐、Worker 部分（根 SW 注销策略删除批
定）、测试/打包未齐（四处同步 + Dockerfile/部署配置/CI 全树
tripwire 已锁）、回滚已备。证据不齐，本批不删树。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。

## 第十三批片B 核查（基线 e6efc348，分支 fe13/console-20261219）

防撞实测：治理 `governance/merge-20261219c` 487cd1d7 在途（相对
基线 ahead 44 / behind 144，工作区干净），其 diff 触 console 主题/
签章、console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`tests/test_botconsole2_h3.py` 等步1/3/5
面，逐文件核实不触本批三文件（`start-jarvis.bat`、本登记、
`tests/test_console_retirement_repoint.py`）；fe13 他两片
（teach-retry / visual-buttons）仍在基线无 diff。主树
YHD-fwire-merge（integration e6efc348）脏态 2303 处、`console/`
69 文件删除仍为未暂存脏态（另 console-src tokens.css 一处已暂存
修改），步1 未落定，不重复、不代提交；治理 diff 改 console/theme
与签章，步1 落定合并时该面须语义处置（同第九至十二批）。

实测计数（`git grep e6efc348`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第十二批同口径 190，不增）、tests 引用 47、src 引用 24、
.github 引用 2、scripts 27、packaging 8、docs 35、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销（第十二批），归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：一键启动器 `start-jarvis.bat`（桌面快捷方式目标、便携包根文件）两处硬要求 `console\index.html`，不在四处必备清单守卫内——步1 删除落定后 ui2 齐全的包也会被启动器挡下。本批改要求 `ui2-workbench\index.html`（随包必备项，GBK+CRLF 保留）并入步3 守卫；部署 tripwire 扩 `.env.example`（CONSOLE_DIST 只许空占位、不得预设回滚）。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 6 文件仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变（第十二批严格面在位） |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批）、外部兼容未齐
（启动器已不再以旧包为启动前置，NSI 旧标志/升级签章仍待裁定）、
Worker 部分（根 SW 注销策略删除批定）、测试/打包未齐（四处
同步 + Dockerfile/部署配置/CI 全树/启动器 tripwire 已锁）、
回滚已备。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第十四批片B 核查（基线 f1e2d792，分支 fe14/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7（第十三批
后未推进、未合并入基线，相对基线 ahead 44 / behind 160，工作区
干净），其 diff 160 文件触 console 主题/签章、console-src Workbench、
`packaging/stage_payload.py`、`src/gateway/selfmod.py` 等步1/3/5 面，
逐文件核实不触本批四文件（`start-jarvis-gateway.bat`、
`scripts/start_jarvis.py`、本登记、
`tests/test_console_retirement_repoint.py`）。主树 YHD-fwire-merge
（integration f1e2d792）脏态 2322 处、`console/` 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。

实测计数（`git grep f1e2d792`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 190
（第十三批同口径 190，不增）、tests 引用 47、src 引用 24、
.github 引用 2、scripts 27、packaging 8、docs 35、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：源码一键启动链（README 最简办法 / Makefile LAUNCHER）双重硬门旧 console 且不在守卫内——`start-jarvis-gateway.bat` 步3 要求不存在的 `apps\console\console\dist\index.html` 并试图在不存在目录 npm 构建，必挡启动（.sh 等价物无此门）；`scripts/start_jarvis.py` 单端口模式硬要求 `console/index.html`，步1 删除落定后 ui2 齐全也 FAIL。本批 bat 死构建门整删（--vite 由 start_jarvis.py 自查，UTF-8+CRLF 保留），单端口改 ui2-workbench 在位即放行、双缺才 FAIL，守卫入步3。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批）、外部兼容未齐
（安装版与源码一键启动器均不再以旧包为启动前置，NSI 旧标志/
升级签章仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、
测试/打包未齐（四处同步 + Dockerfile/部署配置/CI 全树/启动器
tripwire 已锁）、回滚已备。证据不齐，本批不删树。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。

## 第十五批片B 核查（基线 4b4440ae，分支 fe15/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十四批后未推进、未合并入基线，相对基线 ahead 44 / behind
172，工作区干净），其 diff 160 文件触 console 主题/签章、
console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`scripts/release/freeze_checks.py` 等
步1/3/5 面，逐文件核实不触本批四文件
（`scripts/release/preflight.py`、`packaging/build_release.py`、
本登记、`tests/test_console_retirement_repoint.py`）。
integration 已由 4b4440ae 前进至 1c25599b（dual-engine 十批，
console 面未动）；主 integration 工作树 YHD-fwire-merge 脏态
2343 处、`console/` 69 文件删除仍为未提交脏态，步1 未落定，
不重复、不代提交、不碰主树。注：YHD-s3-rebuild 为
jarvis-v1-rebuild 干净树（console 70 文件在位），非本退役主树。

实测计数（`git grep 4b4440ae`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 189
（第十四批 190，-1 为 `src/api/knowledge_api.py` 引用已清）、
tests 引用 47、src 引用 23（第十四批 24）、.github 引用 2、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口两处且不在四处必备清单守卫内：发布预检 `scripts/release/preflight.py` gate_frontend 只硬要求旧 console（缺 console/index.html 或 assets 无 .js 即 FAIL），步1 删除落定后 ui2 齐全的树也被挡打包——改 ui2-workbench 为唯一硬门、旧包只标注在位与否（四态实测：ui2-only PASS、console-only FAIL、both PASS、none FAIL）；`packaging/build_release.py` NSIS fixture 必备清单声称与 NSI 装后核对块一致却漏 ui2-workbench/index.html（NSI 实查该项）——补入清单。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批；发布预检已改
ui2 硬门、NSIS fixture 清单已补 ui2）、外部兼容未齐
（启动器与发布预检均不再以旧包为前置，NSI 旧标志/升级签章
仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、测试/打包
未齐（四处同步 + Dockerfile/部署配置/CI 全树/启动器/预检
tripwire 已锁）、回滚已备。证据不齐，本批不删树。未动固定名/
staging/releases/latest，未正式发布，enterprise/ee 未碰。

## 第十六批片B 核查（基线 f4f9e223，分支 fe16/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十五批后未推进、未合并入基线，相对基线 ahead 44 / behind
192，工作区干净），其 diff 160 文件触 console 主题/签章、
console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`scripts/release/freeze_checks.py` 等
步1/3/5 面，逐文件核实不触本批四文件
（`packaging/brand_guard.py`、`tests/test_brand_guard.py`、
本登记、`tests/test_console_retirement_repoint.py`）。
integration 已由 f4f9e223 前进至 f3cfb57d（dual-engine 十一批，
32 文件 console 面零触及，计数同数）；主 integration 工作树
YHD-fwire-merge 脏态 2359 处、`console/` 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。

实测计数（`git grep f4f9e223`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 189
（第十五批同口径 189，不增）、tests 引用 47、src 引用 23、
.github 引用 2、scripts 27、packaging 8、docs 33、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮；
新增针只落在已计数文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：品牌门 `packaging/brand_guard.py` PAYLOAD_SURFACES 只硬要求旧 console 三件（index/manifest/sw），ui2 三件不在固定核对面、REPO_SCAN_DIRS 只扫 console-src 不扫 ui2-clean/frontend 作者源——步1 删除落定后 ui2 齐全的 payload 也被品牌门挡，且 ui2 作者源禁词无人扫。现 ui2 三件为必备固定面（无 lockup 字面实测，只查禁词/版本不硬造）、console 三件降为在位才查（lockup 照查）、仓库扫描补 ui2-clean+frontend；四态实测 ui2-only PASS、console-only FAIL、both PASS、none FAIL，旧包/ui2 禁词与旧包缺 lockup 均拦。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批；发布预检与品牌门
均已改 ui2 硬门、NSIS fixture 清单已补 ui2）、外部兼容未齐
（启动器/发布预检/品牌门均不再以旧包为前置，NSI 旧标志/
升级签章仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、
测试/打包未齐（四处同步 + Dockerfile/部署配置/CI 全树/启动器/
预检/品牌门 tripwire 已锁）、回滚已备。证据不齐，本批不删树。
未动固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。

## 第十七批片B 推进（基线 37ebf7b9，分支 fe17/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十六批后未推进、未合并入基线，相对基线 ahead 44 / behind
218，工作区干净），其 diff 160 文件触 console 主题/签章、
console-src Workbench、`packaging/stage_payload.py`、
`src/gateway/selfmod.py`、`scripts/release/freeze_checks.py` 等
步1/3/5 面，逐文件核实不触本批四文件
（`scripts/release/package-frozen.ps1`、
`scripts/acceptance/installed_copy_drift.py`、本登记、
`tests/test_console_retirement_repoint.py`）。
主 integration 工作树 YHD-fwire-merge（@37ebf7b9）脏态 2375 处、
`console/` 69 文件删除仍为未提交脏态，步1 未落定，不重复、
不代提交、不碰主树。

实测计数（`git grep 37ebf7b9`，排除 console/console-src 两树）：
console/ 跟踪 69、console-src/ 跟踪 106、树外引用文件 189
（第十六批同口径 189，不增）、tests 引用 47、src 引用 23、
.github 引用 2、scripts 27、packaging 8、docs 33、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮；
新增针只落在已计数文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口两面且不在既有守卫内：发布核验 `scripts/release/package-frozen.ps1`（release-pipeline 唯一对外命令复用）前端新鲜度门只硬要求 console\index.html 并比 console-src 新旧、ui2 不在门内——步1 删除落定后 ui2 齐全也 FAIL 发布；`scripts/acceptance/installed_copy_drift.py` 前端同源只比 console/assets，ui2-workbench/index.html 从不比对（装旧 ui2 查不出）且步1 后两侧无旧包也恒报 diff。现 ui2 为硬门/必比，旧包在位才查新鲜度/同源（在位陈旧/单侧在位仍 FAIL/diff，不弱化现门）、缺席只标注/不计行，守卫入 test_step3。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 已带 ui2，旧 Node 阶段待删除批；发布预检、品牌门
与发布核验新鲜度/同源门均已改 ui2 硬门、NSIS fixture 清单已补
ui2）、外部兼容未齐（启动器/发布预检/品牌门/发布核验均不再以
旧包为前置，NSI 旧标志/升级签章仍待裁定）、Worker 部分（根 SW
注销策略删除批定）、测试/打包未齐（四处同步 + Dockerfile/部署
配置/CI 全树/启动器/预检/品牌门/发布核验 tripwire 已锁）、回滚
已备。证据不齐，本批不删树。未动固定名/staging/releases/latest，
未正式发布，enterprise/ee 未碰。

## 第十八批片B 核查（基线 67e229ef，分支 fe18/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十七批后未推进、未合并入基线，相对基线 ahead 44 / behind
239），其 diff 160 文件触 console 主题/签章、console-src
Workbench、`packaging/stage_payload.py`、`src/gateway/selfmod.py`、
`scripts/release/freeze_checks.py` 等步1/3/4/5 面，逐文件核实
不触本批三文件（`scripts/build_cloud_bundle.py`、本登记、
`tests/test_console_retirement_repoint.py`）。主 integration
工作树 YHD-fwire-merge（@67e229ef）脏态 2392 处、`console/`
69 文件删除仍为未提交脏态，步1 未落定，不重复、不代提交、
不碰主树（YHD-s3-rebuild 为 jarvis-v1-rebuild 干净树，非退役
主树）。

实测计数（登记口径 `git grep 67e229ef`，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 189（第十七批
同口径 189，不增）、tests 引用 47、src 引用 23、.github 引用
2、scripts 27、packaging 8、docs 33、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。
无回潮；新增针只落在已计数文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：单端口发布包构建 `scripts/build_cloud_bundle.py` 此前只带旧 console、硬要求 console/index.html、ui2-workbench 不入包——包内根入口只能回落旧包、/ui2 不挂载，且便携包根 start-jarvis.bat（第十三批已改要求 ui2 入口）被自家包挡启动，步1 删除落定后 ui2 齐全也构建 FAIL。现 ui2 为硬门并随包（网关默认解析 `<root>/ui2-workbench`）、旧包在位才带作回滚面、缺席只标注，守卫入 test_step3 + 四态功能测试。同类复扫：freeze_checks 属步4 签章且治理在途不双改、桌面 console_ready 仅警告非硬门、build_windows_installer/stage_payload 属四处原子批。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release/freeze_checks 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod 仍指 console-src 19 处，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批。sup_frontend 3 条陈旧断言（Esc closeDrawer、toast !important、bc-comp-close）实跑确认属 ui2 作者源行为面、非本退役核销面，登记交按钮/视觉面，不在本批双改 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 与单端口发布包均已带 ui2，旧 Node 阶段待删除批；
发布预检、品牌门、发布核验与发布包构建均已改 ui2 硬门、NSIS
fixture 清单已补 ui2）、外部兼容未齐（启动器/发布预检/品牌门/
发布核验/发布包构建均不再以旧包为前置，NSI 旧标志/升级签章
仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、测试/打包
未齐（四处同步 + Dockerfile/部署配置/CI 全树/启动器/预检/
品牌门/发布核验/发布包 tripwire 已锁）、回滚已备。证据不齐，
本批不删树。未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。

## 第十九批片B 核查（基线 11f7eb38，分支 fe19/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十八批后未推进、未合并入基线，相对基线 ahead 44 / behind
263），其 diff 160 文件触 console 主题/签章、console-src
Workbench、`packaging/stage_payload.py`、`src/gateway/selfmod.py`、
`scripts/release/freeze_checks.py` 等步1/3/4/5 面，逐文件核实
不触本批四文件（`src/desktop/diagnostics.py`、
`tests/desktop/test_desktop_system_layer.py`、本登记、
`tests/test_console_retirement_repoint.py`）。主 integration
工作树 YHD-fwire-merge（@11f7eb38）脏态 2409 处、`console/`
69 文件删除仍为未提交脏态，步1 未落定，不重复、不代提交、
不碰主树。

实测计数（登记口径 `git grep 11f7eb38`，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 189（第十八批
同口径 189，不增）、tests 引用 47、src 引用 23、.github 引用
2、scripts 27、packaging 8、docs 33、
`JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY` 引用 33 文件。
无回潮；新增针只落在已计数文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：桌面一键诊断静态资源面只查旧 console——`_collect_static_assets` 只读 console/index.html 引用、`_collect_startup_check` 只看 console_index 并建议补齐 console 目录、摘要建议 console 目录 npm run build；步1 删除落定后 ui2 齐全的安装被误报白屏（console_assets_missing detected），ui2 缺失而旧包在位时反报齐全漏报真白屏（四态实测双向错）。现 ui2 为必查主面（JARVIS_UI2_DIR 覆盖同服务契约）、旧包在位才查（残缺仍报）、缺席只标注 present/configured，启动自检加 ui2_index 且只有 ui2 缺失才给补装动作，守卫入 test_step3 + 四态功能测试。四处必备清单条目本批不动，原子批 + 镜像/安装冒烟仍交治理串行。同类复扫：repair.py 资产重展开属删除批改指面、boot_report 仅字段、launch_installed 已 is_dir 守卫、smoke_release_ui 属步6 测试面、freeze_checks 步4 且治理在途 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release/freeze_checks 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批。sup_frontend 3 条陈旧断言实跑仍 3 败 2 过，属 ui2 作者源行为面、非本退役核销面，登记交按钮/视觉面，不在本批双改 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 与单端口发布包均已带 ui2，旧 Node 阶段待删除批；
发布预检、品牌门、发布核验、发布包构建与桌面诊断静态面均已
改 ui2 硬门/必查、NSIS fixture 清单已补 ui2）、外部兼容未齐
（启动器/发布预检/品牌门/发布核验/发布包构建/诊断均不再以
旧包为前置，NSI 旧标志/升级签章仍待裁定）、Worker 部分（根 SW
注销策略删除批定）、测试/打包未齐（四处同步 + Dockerfile/部署
配置/CI 全树/启动器/预检/品牌门/发布核验/发布包/诊断 tripwire
已锁）、回滚已备。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 治理接管分片 D 核销（基线 60c31896，分支 governance-takeover/authority-sidecar-20261219）

防撞实测：integration HEAD `60c31896` 与简报一致；治理枝
`governance/merge-20261219c` 相对合并基点在步3–6 相关面只动
4 文件（`packaging/stage_payload.py`/`scripts/release/freeze_checks.py`
的 taskiq 删除归分片 B、`src/gateway/selfmod.py` deprecated
标记归分片 A、notices 模板），无 console 步3–6 可收编项——
前端 4–18 批已取代其面。fe19/console（`2c213ffa` diagnostics
静态资产门）未合并入 integration，属前端线在途，本片不取不撞。
实测计数（`git grep 60c31896`，排除两树）：console/ 跟踪 69、
console-src/ 跟踪 106、树外引用文件 189、tests 引用 47、
.github 引 console-src 恰 ci.yml + first-run-e2e.yml。步1 仍未
落定（主树删除未提交），本片不删树、不硬删 console。

| 步 | 结论 | 本片核销 / 真缺口处置 |
|---|---|---|
| 3 打包同步 | 已被前端批取代大部；真缺口 1 处已修 | 启动器（13/14 批）、预检/品牌门（15/16 批）、发布核验/同源（17 批）、cloud bundle（18 批）、Dockerfile 带 ui2（9 批）均已 ui2 硬门+旧包在位才查，四处必备清单同步守卫在位。真缺口：`packaging/make_release.py` app-tree 仍硬要求旧 console 入口且无条件验来源记录，ui2 齐全的树被挡——本片改 ui2 硬门、旧 console 在位才验 provenance。原子去 console 必备项 + 安装冒烟仍交删除批（步1/2 前置未齐） |
| 4 升级契约 | 治理裁定 + 真缺口已修 | 裁定 present-only：签章主址 `frontend-contract.json`（app 根）、旧址 `console/console-contract.json` 过渡镜像（两处在位逐字节一致，漂移拒绝）；签章含 ui2 指纹（`ui2_fingerprint/ui2_files`），ui2 在签章内必验、旧 console 在位才验、两面皆无或在位未签章拒绝。`console_contract`（verify_package/verify_installed/build_stamp）、三处签章端（stage_payload/build_release/make_release）、freeze 前端门（ui2 硬门+逐文件同源、旧包在位才查）全链同步。老包兼容：旧格式签章（仅 console 指纹、旧址）仍可验（既有测试）；ui2-only 新包被旧校验器显式拒绝（fail-closed），删除批须待新校验器进场后才可去旧包。`scripts/release/freeze_checks.py` 前端门同批改 present-only |
| 5 自改/自升门禁 | 核销，未改指（安全裁定） | selfmod/selfupgrade 6 文件仍指 console-src（allowlist/构建门/版本真相源/暂存）。改指 ui2-clean = 把现行工作台源码开放给自改面，属安全裁定不擅自执行；关闭前端自改面同理。本片加守卫锁：allowlist 不得静默扩到 ui2-clean/frontend，改指须显式裁定同批更新守卫。版本真相源（console-src/package.json）迁移随删除批 |
| 6 CI/测试 | 已被前端批取代大部；无真缺口可安全执行 | CI 回潮守卫（10/12 批）锁 workflow 引 console-src 恰两件只许缩不许涨；first-run-e2e 仍构建旧树 promote、ci console-readability 仍构建 console-src——改验 ui2 须 CI 真跑证据，本片无 CI 运行面不盲改，交删除批前置（e2e 改 ui2 跑绿）。tests 引用 47 逐个删/改指随删除批。本片新增守卫：步4 签章端同步、步5 自改面锁（test_console_retirement_repoint） |

十查状态不变（步1 未落定、观察未归零、构建/外部兼容/测试
打包未齐）；步4 外部兼容面由「未裁定」推进为「present-only
裁定+全链落地+老包兼容测试」，删除批前置仍缺步1/2 与安装
冒烟。未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。附注：`test_release_reproducibility` 与
`test_upgrade_v5_release_pipeline` 的 make_release 夹具自双引擎
第九批 payload 门起即与门不一致（夹具桩 sidecar/manifest，
门要求真随包集+官方 node 哈希），本片实测同因失败、非本片
引入，交双引擎线修夹具（真随包集或门 mock 二选一裁定）。
## 第二十批片B 核查（基线 d5bf2a51，分支 fe20/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第十九批后未推进、未合并入基线，相对基线 ahead 44 / behind
281），其 diff 160 文件触 console 主题/签章、console-src
Workbench、`packaging/stage_payload.py`、`src/gateway/selfmod.py`、
`scripts/release/freeze_checks.py` 等步1/3/4/5 面，逐文件核实
不触本批三文件（`scripts/check_frontend_guardrails.py`、本登记、
`tests/test_console_retirement_repoint.py`）。主 integration
工作树 YHD-fwire-merge（@d5bf2a51）脏态 2420 处、`console/`
69 文件删除仍为未提交脏态，步1 未落定，不重复、不代提交、
不碰主树。

实测计数（登记口径 `git grep d5bf2a51`，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 189（第十九批
同口径 189，不增）、tests 引用 47、src 引用 23、.github 引用
2、scripts 27、packaging 8、docs 33、`JARVIS_CONSOLE_DIST|
JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮；新增针只落在已
计数文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、HEAD 仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：前端护栏 `scripts/check_frontend_guardrails.py` 是 `packaging/build_release.py` 发布硬门（all 非零即停），五项 canon/reachability/fingerprint/dom/copy 全只查旧 console、ui2 不在门内——步1 删除落定后 ui2 齐全也 FAIL，reachability 甚至抛 FileNotFoundError 崩（legacy 缺席 + ui2 在位实测复现）。现 ui2 为必查主面入 all（入口 + manifest 引用不悬空）、旧包五项在位才查（console/ 有文件即在位、残缺照报不崩不弱化）、缺席只标注跳过，显式点名 legacy 子项仍照查，守卫入 test_step3 + 四态功能测试。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行。同类复扫：make_release/freeze_checks 属步4 签章且治理在途、repair 删除批改指面、smoke_release_ui/startup_reach_login 步6 测试面、service.console_ready 无消费面、desktop/app 仅警告、Dockerfile 旧 Node 阶段删除批 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release/freeze_checks 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批。sup_frontend 3 条陈旧断言登记交按钮/视觉面，不在本批双改 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 与单端口发布包均已带 ui2，旧 Node 阶段待删除批；
发布预检、品牌门、发布核验、发布包构建、桌面诊断与前端护栏
均已改 ui2 硬门/必查、NSIS fixture 清单已补 ui2）、外部兼容
未齐（启动器/发布预检/品牌门/发布核验/发布包构建/诊断/护栏
均不再以旧包为前置，NSI 旧标志/升级签章仍待裁定）、Worker
部分（根 SW 注销策略删除批定）、测试/打包未齐（四处同步 +
Dockerfile/部署配置/CI 全树/启动器/预检/品牌门/发布核验/
发布包/诊断/护栏 tripwire 已锁）、回滚已备。证据不齐，本批
不删树。未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。

## 第二十一批片B 核查（基线 e0f92222，分支 fe21/console-20261219）

防撞实测：治理 `governance/merge-20261219c` tip 仍 487cd1d7
（第二十批后未推进、未合并入基线，相对基线 ahead 44 / behind
307），其 diff 160 文件触 console 主题/签章、console-src
Workbench、`packaging/stage_payload.py`、`src/gateway/selfmod.py`、
`scripts/release/freeze_checks.py` 等步1/3/4/5 面，逐文件核实
不触本批三文件（`scripts/ops/audit_console_readability.py`、
本登记、`tests/test_console_retirement_repoint.py`）。主
integration 工作树 YHD-fwire-merge（已推进 a2a5671f）脏态
2476 处、`console/` 69 文件删除仍为未提交脏态，步1 未落定，
不重复、不代提交、不碰主树。

实测计数（登记口径 `git grep e0f92222`，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 189（第二十批
同口径 189，不增）、tests 引用 47、src 引用 23、.github 引用
2、scripts 27、packaging 8、docs 33、`JARVIS_CONSOLE_DIST|
JARVIS_DEFAULT_ENTRY` 引用 33 文件。无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：CI 可读性诊断门 `scripts/ops/audit_console_readability.py`（ci.yml Run readability audit，WCAG 违规即红）ui2 已必查 fail-closed，但旧 console 亦硬要求——`run()` 先 `page_keys()` 读 console-src registry（缺失 SystemExit）、每形态 `boot_console` 未就绪即 FAIL，步1/8 删除落定后 ui2 齐全也红、甚至查 ui2 前先死（legacy 缺席 + ui2 在位实测复现 exit1）。现旧包在位才查（console/ 或 CI 构建产物 console-next/ 有文件、`JARVIS_CONSOLE_DIST` 指向在位目录、或显式 `JARVIS_AUDIT_CONSOLE_BASE` 任一在位，残缺/未就绪照报不弱化），缺席只标注跳过表面二，ui2 必查不变，守卫入 test_step3 + 四态功能测试。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行。同类复扫：make_release/freeze_checks 属步4 签章且治理在途、repair 删除批改指面、smoke_release_ui/startup_reach_login 步6 测试面、a11y_contrast/check_docs_ui_terms/i18n_coverage 未接 CI 门（手动脚本随删除批处置）、build_console/console_provenance/resign_console 步4 签章面、Dockerfile 旧 Node 阶段删除批 |
| 4 升级契约 | 门槛未齐，未执行 | console_contract 签章改 ui2 指纹或退役须治理裁定 + 老包升级兼容实测，未裁定不删；make_release/freeze_checks 来源指纹门属本步串行面，本批不双改 |
| 5 自改/自升门禁 | 引用面复核，未执行 | 治理 diff 触 src/gateway/selfmod.py，不双改；selfmod/selfupgrade 仍指 console-src，版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（.github 全树四针回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿为前置）；tests 引用 47，逐个删/改指随删除批。sup_frontend 陈旧断言登记交按钮/视觉面，不在本批双改 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/3/4/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处，启动器/构建入口/.env 模板已纳入）、
插件/事件部分（插件面清零守卫）、CSS 主题清零守卫、构建未齐
（Dockerfile 与单端口发布包均已带 ui2，旧 Node 阶段待删除批；
发布预检、品牌门、发布核验、发布包构建、桌面诊断、前端护栏
与 CI 可读性诊断均已改 ui2 硬门/必查、NSIS fixture 清单已补
ui2）、外部兼容未齐（启动器/发布预检/品牌门/发布核验/发布包
构建/诊断/护栏/可读性审计均不再以旧包为前置，NSI 旧标志/
升级签章仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、
测试/打包未齐（四处同步 + Dockerfile/部署配置/CI 全树/启动器/
预检/品牌门/发布核验/发布包/诊断/护栏/可读性审计 tripwire
已锁）、回滚已备。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第二十二批片B 核查（基线 641a3526，分支 fe22/console-20261219）

防撞实测：治理合并已入 integration——governance-takeover/merge
a2a5671f 为基线祖先，0763e368 已语义移植步3-6（make_release
ui2 硬门/旧包 present-only、步4 frontend-contract.json 主签章 +
旧镜像 + ui2 指纹、freeze payload present-only、步5 锁定待裁定、
步6 CI 锁定）。governance/merge-20261219c 原分支 tip 仍
487cd1d7 未合并（相对基线 ahead 44 / behind 342），其 diff 160
文件触 console 主题/签章、stage_payload、freeze_checks（仅
taskiq 两行）、selfmod，逐文件核实不触本批拟改
check_frontend_source，不双改。主树 YHD-fwire-merge
（integration 641a3526）脏态 2487 处、console/ 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。

实测计数（登记口径 git grep 641a3526，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 190（第二十一批
189，+1 为治理新增 docs/DUAL-ENGINE-REGISTRY.md 登记文档提及，
非代码回潮）、tests 引用 47、src 引用 23、.github 引用 2、
scripts 27、packaging 8、docs 34、JARVIS_CONSOLE_DIST|
JARVIS_DEFAULT_ENTRY 引用 33 文件。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 治理移植后 make_release 已 ui2 硬门/旧包 present-only，四处必备清单仍同含 console+ui2 原子批未动。新真缺口：冻结发布硬门 freeze_checks frontend-source（package-frozen.ps1 两处 Invoke-PyGate）硬要求 console-src 目录且指纹基线只覆盖旧源码，ui2 作者源不在基线内——步8 删树后 ui2 齐全也挡发布（sparse 树实测 exit2）、ui2 漂移无人门。现 ui2 作者源（ui2-clean + frontend/src）必查指纹入基线 ui2_source_fingerprint（旧基线无此字段只警告待采集），旧 console-src 在位才查（原指纹比对不变、残缺照报）、缺席标注跳过，capture 双指纹且旧包缺席不覆写旧指纹；守卫入 test_step3 + 五态功能测试。同类复扫：guardrails/readability/brand_guard/preflight/package-frozen 新鲜度/start_jarvis/launch_installed/installed_copy_drift/smoke_payload 均已 ui2 必查/present-only；diagnostics 必备清单属四处原子批；smoke_release_ui/startup_reach_login/a11y_console_acceptance 步6 测试面；a11y_contrast/check_docs_ui_terms/i18n_coverage 未接 CI 门；verify_deployment_gate_vars 为部署 tripwire；build_console/console_provenance/resign 步4 签章面；repair 删除批；Dockerfile 旧 Node 阶段删除批 |
| 4 升级契约 | 治理移植已落地部分 | frontend-contract.json 主签章 + 旧镜像 + ui2 指纹已入（0763e368），旧包仍可验、ui2-only 对旧校验器 fail-closed；console_contract 签章退役与老包升级兼容实测仍待裁定 |
| 5 自改/自升门禁 | 锁定待裁定 | selfmod/selfupgrade 仍指 console-src，治理移植登记锁定至显式裁定；版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，未执行 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿需 CI 证据）；tests 引用 47，逐个删/改指随删除批。sup_frontend 陈旧断言登记交按钮/视觉面，不在本批双改 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets（82958B 在位），window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处）、插件/事件部分（插件面清零守卫）、
CSS 主题清零守卫、构建未齐（Dockerfile 与单端口发布包均已带
ui2，旧 Node 阶段待删除批；启动器/发布预检/品牌门/发布核验/
发布包构建/桌面诊断/前端护栏/可读性审计/冻结源码门均已改 ui2
硬门/必查）、外部兼容未齐（NSI 旧标志/升级签章仍待裁定）、
Worker 部分（根 SW 注销策略删除批定）、测试/打包未齐（四处
同步 + 各 tripwire 已锁）、回滚已备。证据不齐，本批不删树。
未动固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。

## 第二十三批片B 核查（基线 91d5e32a，分支 fe23/console-20261219）

防撞实测：基线 integration 91d5e32a（fe22 合并）；工作期间
integration 推进至 3b2f13a6（v3mm 多模态合并），逐文件核实
不触本批五文件，待串行合并。主树 YHD-fwire-merge 脏态 2547
处、`console/` 69 文件删除仍为未提交脏态，步1 未落定，不
重复、不代提交、不碰主树。

实测计数（登记口径 git grep 91d5e32a，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 190、tests 引用
47、src 引用 23、JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY
引用 33 文件，与第二十二批全同无回潮；本批新增针只落在已
计数文件（repair.py 不入登记口径、退役测试已计数）。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69；落定合并后根回落自动只剩 ui2 |
| 2 观察归零 | 观察中，核销面在位 | 双计数 + configured_entry + legacy_bundle_present + console_dist_configured + observation_started_at 经 /v1/startup 回环 provider 核销，归零证据待观察期；删除门仍 = 双归零（旧包在位 + 观察窗足够长）或 Hughes 裁定 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：桌面一键修复静态资源面此前只查旧 console——`src/desktop/repair.py` asset_state 只读 console/index.html 引用、repair_static_assets 只从 payload console 重新展开、collect_status 资产面同源。步1 删除落定后 ui2 齐全的安装被误报缺 index.html 并试图复活旧树（sparse 树 ui2 齐全/console 缺席实测复现），ui2 缺失而旧包在位时反报齐全漏报真白屏。现 ui2 为必查必补主面（JARVIS_UI2_DIR 覆盖同服务/诊断契约、payload ui2-workbench 为补齐来源）、旧包在位或显式钉住才查才补（残缺照报、异构建来源照拒，不弱化）、整树缺席只标注 present=False 不复活；missing 带面名前缀不混同名文件，守卫入 test_step3 + 四态功能测试。同类复扫：diagnostics/guardrails/readability/brand_guard/preflight/package-frozen/start_jarvis/cloud_bundle/freeze 均已 ui2 必查/present-only；desktop/app 旧包警告标签与 service.console_ready 无消费面属删除批清理；smoke_release_ui/startup_reach_login/a11y_console_acceptance 步6 测试面；a11y_contrast/check_docs_ui_terms/i18n_coverage 未接 CI 门；verify_openapi_contract/verify_dependency_declaration_surface 仅注释提及；Dockerfile 旧 Node 阶段删除批。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | frontend-contract.json 主签章 + 旧镜像 + ui2 指纹已入（0763e368），旧包仍可验、ui2-only 对旧校验器 fail-closed；console_contract 签章退役与老包升级兼容实测仍待裁定 |
| 5 自改/自升门禁 | 锁定待裁定 | selfmod/selfupgrade 仍指 console-src，治理移植登记锁定至显式裁定；版本真相源迁移与前端自改面去留须治理裁定 |
| 6 CI/测试 | 前置未齐，sup_frontend 已核销 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿需 CI 证据）；tests 引用 47 逐个删/改指随删除批。sup_frontend 3 条陈旧断言本批核销（等强锚点更新、行为未弱化）：Esc closeDrawer 已由 toggleMenu(false)+toggleMobileMenu(false) 等强替代；toast pointer-events !important 已由级联层根治清零、基规则 pointer-events:none 承担；bc-comp-close 已 island 化（computer-island className×2 + bridge.onClose→宿主 jcCloseComp 同收三处）。实跑 3 败 2 过→5/5 过 |
| 7 资产 | 已执行（第五批） | 吉祥物原图已迁 src/desktop/assets，window_icon 去 console 依赖守卫在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删。清零守卫面不变 |

十查状态：动态路由观察中（核销面在位，归零证据待观察期）、
注册/反射部分、配置 env 33 文件待删除批同批移除（部署显式指
旧包面 tripwire 锁定 1 处）、插件/事件部分（插件面清零守卫）、
CSS 主题清零守卫、构建未齐（Dockerfile 与单端口发布包均已带
ui2，旧 Node 阶段待删除批；启动器/发布预检/品牌门/发布核验/
发布包构建/桌面诊断/桌面修复/前端护栏/CI 可读性审计/冻结
源码门均已改 ui2 硬门/必查）、外部兼容未齐（NSI 旧标志/升级
签章仍待裁定）、Worker 部分（根 SW 注销策略删除批定）、测试/
打包未齐（四处同步 + 各 tripwire 已锁）、回滚已备。证据不齐，
本批不删树。未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。

## 第二十四批片B 核查（基线 79de371e，分支 fe24/console-20261219）

防撞实测：基线 integration 79de371e（fe23 合并 + v3d 合并）；
sparse worktree YHD-fe24-console。主树 YHD-fwire-merge 脏态
2574 处、`console/` 69 文件删除仍为未提交脏态，步1 未落定，
不重复、不代提交、不碰主树。

实测计数（登记口径 git grep 79de371e，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 192（fe23 登记
190，+2 均为 tests：fe23 repair 测试文件入计数 + v3d 新增
tests/gateway/test_skill_share.py 读 console-src
CapabilityCenter 钉技能分享入口——该入口目前只在旧面、ui2
技能面无同等入口，登记交按钮/ui2 真接面，不在本批双改）、
tests 引用 49、src 引用 23、docs 36（与 fe23 基线同口径实测
36 全同）、scripts 27、packaging 8、.github 2、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件。
除上两测试文件外无回潮。作者源（剥 islands bundle）943,811B，
innerHTML 0、data-act 0、addEventListener 2（SW 注册 1 +
委托分发 1）、!important 0。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69 |
| 2 观察归零 | 观察中，核销面在位 | 同 fe23，归零证据待观察期 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：WCAG 对比度门 scripts/a11y_contrast.py（tests/test_a11y_contrast.py 进 pytest 门）此前只解析旧三面 tokens/classic/future，ui2 主面调色板不在门内，且步1/8 删除落定后 ui2 齐全也 FileNotFound 红（sparse 树实测复现 exit1）。现 ui2-clean/index.html :root 必查 fail-closed（19 对按实有 color: 用法：正文/次要/弱化/强调/语义色/on-ink/on-accent/电脑区/焦点，4.5:1、焦点 3:1），旧三面 present-only（在位含残缺照查照报、整文件缺席标注跳过）；旧三面在位全量 46 对 0 失败实测，守卫入 test_step3 四态功能测试。同类复扫：i18n_coverage/check_docs_ui_terms 仍只指旧面（前者有 pytest 门、后者手动），随后续批同法改指或删除批处置；skill_share 入口只在旧面登记交按钮面；diagnostics/guardrails/readability/brand_guard/preflight/freeze/repair/cloud_bundle 均已 ui2 必查/present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe23，签章退役与老包兼容待裁定 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe23 |
| 6 CI/测试 | 前置未齐，sup_frontend 无过期 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件；tests 引用 49 逐个删/改指随删除批。sup_frontend 5/5 实跑全过，无陈旧断言待核销 |
| 7 资产 | 已执行（第五批） | 同 fe23 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe23，构建/外部兼容/测试打包面新增 a11y 对比度门
已改 ui2 必查/旧面 present-only。证据不齐，本批不删树。未动
固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。

## 第二十五批片B 核查（基线 2fb53738，分支 fe25/console-20261219）

防撞实测：基线 integration 2fb53738（fe24 合并）；sparse worktree
YHD-fe25-console（首建撞配额，点名移除已合并干净的
fe22/fe23/fe24-console 与 fe24-verify worktree 腾挪，分支保留）。
主树 YHD-fwire-merge 脏态 2602 处、`console/` 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。

实测计数（登记口径 git grep 2fb53738，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 192、tests 引用
49、src 引用 23、docs 36、scripts 27、packaging 8、.github 2、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件，与
fe24 全同无回潮。本批未触 ui2 作者源，innerHTML/data-act/
!important 0、listener 1 口径不变。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69 |
| 2 观察归零 | 观察中，核销面在位 | 同 fe24，归零证据待观察期 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：i18n 覆盖门 scripts/i18n_coverage.py（tests/test_i18n_coverage.py 进 pytest 门）此前只读旧面 jarvis-i18n.js + console-src 13 核心文件，ui2 主面不在门内，且步1/8 删除落定后 ui2 齐全也 FileNotFound 红（sparse 树实测复现 exit1）。现 ui2-clean/index.html 必查 fail-closed 并盘点 CJK 字面量 2649 个（ui2 English 未立项，盘点即未覆盖基线如实登记，不冒充已覆盖、不设假门限），旧面 present-only（在位含残缺照查照报、整面缺席标注跳过）；守卫入 test_step3 四态功能测试。同类复扫：check_docs_ui_terms 仍只认 console-src（手动脚本，REQUIRED 10 词中我的员工/系统设置/模型管理/恢复码/下载恢复材料/成员与权限 6 词 ui2 实测 0 命中，属文档名词与 ui2 改名漂移，随后续批改指 ui2 词表 + 文档同步）；skill_share 入口只在旧面仍交按钮面；diagnostics/guardrails/readability/brand_guard/preflight/freeze/repair/cloud_bundle/a11y 均已 ui2 必查/present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe24，签章退役与老包兼容待裁定 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe24，守卫 test_step5 在位 |
| 6 CI/测试 | 前置未齐 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件；tests 引用 49 逐个删/改指随删除批 |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe24，构建/外部兼容/测试打包面新增 i18n 覆盖门
已改 ui2 必查/旧面 present-only。证据不齐，本批不删树。未动
固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。

## 第二十六批片B 核查（基线 6b75ecf2，分支 fe26/console-20261219）

防撞实测：基线 integration 6b75ecf2（fe25 合并）；sparse
worktree YHD-fe26-console。主树 YHD-fwire-merge 脏态 2807 处、
`console/` 69 文件删除仍为未提交脏态，步1 未落定，不重复、
不代提交、不碰主树。治理 merge-20261219c tip 仍 487cd1d7
未推进。integration 工作期间已推进（dual-engine 合并等），
待串行合并时逐文件核防双改。

实测计数（登记口径 git grep 6b75ecf2，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外引用文件 193（fe25 登记
192，+1 为 tests/gateway/test_skill_manifest.py 读
console-src CapabilityCenter 钉技能分享权限确认入口——与
fe24 skill_share 同类，该入口只在旧面、ui2 技能面无同等
入口，登记交按钮/ui2 真接面，不在本批双改）、tests 引用 50、
src 引用 23、docs 36、scripts 27、packaging 8、.github 2、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件。
除上 +1 外无回潮。196 旧 API 不批量删（api_usage 观察面
只计数，删除仍走观察证据 + 分批批准）。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69，不重复他线 |
| 2 观察归零 | 观察中，证据面统一 | 实查：api_usage（196 候选 + legacy 面，SQLite 跨重启）与 console 双计数（进程内 + 观察窗起点）此前分居管理员 /observability/api-usage 与回环 /v1/startup 两面，删除门核销须拼两处。现 api-usage 快照加法字段 legacy_console_observation 经 app.state provider 带同一唯一读法（零旧包模块引用、不增引用面），未挂载如实 None 与双归零可分；守卫 test_step2。双归零证据仍待观察期，不冒充已归零 |
| 3 打包同步 | 门槛未齐，真缺口已修 | 新真缺口：文档↔UI 名词门 scripts/check_docs_ui_terms.py 此前只读 console-src/src（恢复码/下载恢复材料/成员与权限 3 词只在 theme 面、全树亦红），ui2 主面不在门内，步1/8 删除落定后 ui2 齐全也报目录为空（sparse 树实测复现 11 项红）。现 ui2 作者源必查 fail-closed、旧面 present-only（src ts/tsx + theme/*.js）、10 词逐词核：ui2 实有 4 词（总览/贾维斯/备份与恢复/工作区文件），6 词（我的员工/系统设置/模型管理/恢复码/下载恢复材料/成员与权限）登记 LEGACY_ONLY_UI_TERMS 漂移——删树后逐词报文档词表须同步，不静默放行；sparse 实跑恰 6 项登记漂移、余文档检查全过。守卫 test_step3 四态。另核销 a11y 守卫陈旧断言：深色合并新增 ui2dark 必查面，surfaces 断言同步（只增不减）。四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe25：frontend-contract.json 主签章 + 旧镜像 + ui2 指纹在位，签章退役与老包升级兼容实测待裁定，不硬删 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe25，守卫 test_step5 在位；版本真相源迁移与前端自改面去留待治理裁定 |
| 6 CI/测试 | 前置未齐 | workflow 引 console-src 恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者仍构建旧树 promote，改验 ui2 跑绿需 CI 证据）；tests 引用 50 逐个删/改指随删除批。skill_manifest/skill_share 旧面入口登记交按钮面 |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe25，步2 证据面统一、步3 新增文档名词门已改
ui2 必查/旧面 present-only。证据不齐，本批不删树。未动
固定名/staging/releases/latest，未正式发布，enterprise/ee
未碰。

## 第二十七批片B 核查（基线 854d12c5，分支 fe27/console-20261219）

防撞实测：基线 integration 854d12c5（fe26 合并）；隔离
worktree YHD-fe27-console。主树 YHD-fwire-merge 脏态 2894 处、
`console/` 69 文件删除仍为未提交脏态，步1 未落定，不重复、
不代提交、不碰主树。196 旧 API 不批量删。

实测计数（本批口径 git grep，排除两树）：console/ 跟踪 69、
console-src/ 跟踪 106、树外含 `console/` 文件 193、tests 含
`console-src|console/`（不含 .mjs）50、src 同针 26、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件。与
fe26 登记 69/106/193/50/23/env33 对比：树外/tests/env 全同；
src 针面差为口径与基线推进（6b75ecf2→854d12c5 他线新增
src/upgrade/backups.py 一处、tests 新增 backend-five19/20
space negtests 两处，均非本批）；本批三文件（品牌门、退役
守卫、本登记）改前已在计数内，改后计数不变，无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69，不重复他线 |
| 2 观察归零 | 观察中，证据已统一 | 同 fe26：api-usage 快照 legacy_console_observation 唯一读法在位，双归零证据待观察期，不冒充已归零 |
| 3 打包同步 | 门槛未齐 | 同 fe26：a11y/i18n/文档名词/可读性/冻结源码/修复等门均已 ui2 必查/旧面 present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe26：frontend-contract.json 主签章 + 旧镜像 + ui2 指纹在位，签章退役与老包升级兼容实测待裁定，不硬删 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe26，守卫 test_step5 在位；版本真相源迁移与前端自改面去留待治理裁定 |
| 6 CI/测试 | 前置推进，真缺口已修 | 新真缺口：品牌一致性门 tests/test_brand_consistency.py 三项只读旧面（Workbench.tsx 锁文、console dist 标题/清单、console-src 手机导航），ui2 主面品牌漂移不在门内，步1/8 删除落定后 ui2 齐全也 FileNotFound 红（ui2-only 树实测复现三项全红）。现 ui2 作者源必查 fail-closed（定版标题 JARVIS 贾维斯工作台/清单名 JARVIS 工作台逐字钉住、中文主名在位、旧称与错字不在，形态保护不冒充 Jarvis · 贾维斯锁文字面），旧面 present-only（整面缺席跳过、残缺照报、在位照查不弱化）；守卫 test_step6_brand_gate 四态。workflow 引 console-src 仍恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者改验 ui2 跑绿需 CI 证据）；其余 tests 引用逐个删/改指随删除批。skill_manifest/skill_share 旧面入口仍交按钮面 |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe26，步6 新增品牌门已改 ui2 必查/旧面
present-only。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第二十八批片A 核查（基线 a7aa75a4，分支 fe28/console）

防撞实测：基线 integration a7aa75a4（fe27 合并）；sparse
worktree YHD-fe28-console（.github/config/docs/frontend/
installer/packaging/scripts/sidecar/src/tests/ui2-clean/
ui2-workbench，旧两树缺席正验 present-only）。主树
YHD-fwire-merge 工作期间他线推进至 7734d902、脏态 2908 处、
`console/` 69 文件删除仍为未提交脏态，步1 未落定，不重复、
不代提交、不碰主树。196 旧 API 不批量删。配额腾挪：点名
移除已合并干净的 fe25/fe26/fe27-console 与 fe27-merge
worktree（分支保留）。

实测计数（本批口径 git grep a7aa75a4，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外含 `console/` 文件 194、
tests 含 `console-src|console/` 55、src 同针 26、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件。
与 fe27 登记 69/106/193/50/26/env33 对比 src/env 全同，树外/
tests 差为口径与基线推进他线新增；本批改动文件改前已在计数
内、新增 frontend/src/lib/uiCopyGate.ts 不含旧面引用针
（step8 零引用守卫实测），改后计数不变，无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69，不重复他线 |
| 2 观察归零 | 观察中，证据已统一 | 同 fe27：api-usage 快照 legacy_console_observation 唯一读法在位，双归零证据待观察期，不冒充已归零 |
| 3 打包同步 | 门槛未齐 | 同 fe27：a11y/i18n/文档名词/可读性/冻结源码/修复等门均已 ui2 必查/旧面 present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe27：frontend-contract.json 主签章 + 旧镜像 + ui2 指纹在位，签章退役与老包升级兼容实测待裁定，不硬删 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe27，守卫 test_step5 在位；版本真相源迁移与前端自改面去留待治理裁定（本批版本门改指为其前置，不冒充已迁移） |
| 6 CI/测试 | 前置推进，真缺口已修 | 新真缺口两处同类：①登录文案词表 BANNED_UI_PATTERNS 唯一副本在旧面 console-src/src/lib/uiCopyGate.ts（无前端 import、唯一消费方为后端测试），步1/8 删除落定后收集期 FileNotFound 全红（sparse 树实测复现）；现词表原样迁 frontend/src/lib/uiCopyGate.ts 为唯一权威必查 fail-closed，旧面 present-only 镜像逐项相等（漂移/残缺照报、整面缺席跳过）。②版本门 test_frontend_package_versions_match 先读 console-src package/lock，删除落定后 frontend 齐全也 FileNotFound 红（sparse 实测复现）；现 frontend package/lock 必查 fail-closed 先行，旧面 present-only（整树缺席跳过、残缺照报、漂移照报）。守卫 test_step6_copy_and_version_gates_ui2_not_legacy 五态。同类复扫登记下一候选：test_provider_honesty_surface 只扫 console-src（旧面缺席 skip、ui2 主面 is_mock/虚假宣称不在门内）；skill_manifest/skill_share 旧面入口仍交按钮面；workflow 引 console-src 仍恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者改验 ui2 跑绿需 CI 证据） |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe27，步6 新增文案词表权威与版本门已改
frontend 必查/旧面 present-only。证据不齐，本批不删树。
未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。

## 第二十九批片A 核查（基线 c9c3420e，分支 fe29/console）

防撞实测：基线 integration c9c3420e（fe28 合并）；sparse
worktree YHD-fe29-console（.github/config/docs/frontend/
installer/packaging/scripts/sidecar/src/tests/ui2-clean/
ui2-workbench，旧两树缺席正验 present-only）。主树
YHD-fwire-merge 脏态他线在途、`console/` 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。
196 旧 API 不批量删。配额腾挪：点名移除已合并干净的
fe25-verify 与 fe26-verify worktree（分支保留）。

实测计数（本批口径 git grep c9c3420e，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外含 `console/` 文件 195、
tests 含 `console-src|console/` 55、src 同针 26、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件。
与 fe28 登记 69/106/194/55/26/env33 对比 tests/src/env 全同，
树外 +1 为基线推进他线新增；本批改动三文件改前已在计数内、
无新增文件，改后计数不变，无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69，不重复他线 |
| 2 观察归零 | 观察中，证据已统一 | 同 fe28：api-usage 快照 legacy_console_observation 唯一读法在位，双归零证据待观察期，不冒充已归零 |
| 3 打包同步 | 门槛未齐 | 同 fe28：a11y/i18n/文档名词/可读性/冻结源码/修复等门均已 ui2 必查/旧面 present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 治理移植已落地部分 | 同 fe28：frontend-contract.json 主签章 + 旧镜像 + ui2 指纹在位，签章退役与老包升级兼容实测待裁定，不硬删 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe28，守卫 test_step5 在位；版本真相源迁移与前端自改面去留待治理裁定 |
| 6 CI/测试 | 前置推进，真缺口已修 | 新真缺口（fe28 登记候选）：provider 诚实性门 TestConsoleActuallyDisplaysIt 只扫 console-src/src 且旧面缺席即 skip，顶层 gateway import 还让静态门收集期依赖 pycrdt（sparse 树实测收集红）——ui2 主面「可用于真实调用」/「协作网络」虚假宣称与 is_mock 消费不在门内，步1/8 删除落定后整类静默失效。现 ui2-clean/index.html + frontend/src 必查 fail-closed（谎话两组剥注释查可渲染代码 + is_mock/「Mock · 未真实连接」/simulated_prototype 三钉真消费），旧面 present-only（整面缺席跳过、残缺/含谎话照报），gateway/TestClient 改 fixture 内惰性 import；守卫 test_step6_provider_honesty_gate_ui2_not_legacy 六态。skill_manifest/skill_share 旧面入口仍交按钮面；workflow 引 console-src 仍恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者改验 ui2 跑绿需 CI 证据） |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查状态同 fe28，步6 新增 provider 诚实性门已改 ui2 必查/
旧面 present-only。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第三十批片A 核查（基线 862c6d6c，分支 fe30/console）

防撞实测：基线 integration 862c6d6c（fe29 合并）；sparse
worktree YHD-fe30-console（.github/config/design/docs/frontend/
installer/packaging/scripts/sidecar/src/tests/ui2-clean/
ui2-workbench，旧两树缺席正验 present-only）。主树
YHD-fwire-merge 脏态 2928 处、`console/` 69 文件删除仍为
未提交脏态，步1 未落定，不重复、不代提交、不碰主树。
196 旧 API 不批量删。

实测计数（本批口径 git grep 862c6d6c，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外含 `console/` 文件 195、
tests 含 `console-src|console/` 55、src 同针 26、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件，
与 fe29 登记全同；本批改动文件改前已在计数内（新增 Teach
测试文件不含旧面引用针），改后计数不变，无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定** | 主树 69 删除未提交、基线仍跟踪 69，不重复他线 |
| 2 观察归零 | 观察中，证据已统一 | 同 fe29：api-usage 快照 legacy_console_observation 唯一读法在位，双归零证据待观察期，不冒充已归零 |
| 3 打包同步 | 门槛未齐 | 同 fe29：各门均已 ui2 必查/旧面 present-only；四处必备清单原子批 + 镜像/安装冒烟仍交治理串行 |
| 4 升级契约 | 退役待裁定 | 同 fe29：frontend-contract.json 主签章 + 旧镜像 + ui2 指纹在位，签章退役与老包升级兼容实测待裁定，不硬删 |
| 5 自改/自升门禁 | 锁定待裁定 | 同 fe29，守卫 test_step5 在位；版本真相源迁移与前端自改面去留待治理裁定 |
| 6 CI/测试 | 前置推进，真缺口已修 | 新真缺口：契约漂移门 test_contracts_drift_gate 只读旧面 console-src/src/lib/contracts.ts 且缺席 skip——该文件全仓已不存在，整门恒空转，ui2 主面真消费 dashboard roster/summary/activity/analytics、employees、goals 六端点不在门内，顶层 gateway import 还让收集期依赖 pycrdt（sparse 实测收集红）。现 ui2 作者源必查 fail-closed（六端点真消费逐个钉住、/v1/workflows 登记 legacy-only 新增消费漂移照报），旧面 present-only（在位 >=40 必填字段+嵌套照查、残缺照报、整面缺席不 skip 空转），gateway 惰性 import，slow 只标 HTTP 用例、静态用例默认跑；守卫 test_step6_contracts_gate_ui2_not_legacy 六态。同类复扫登记下一候选：test_w5_frontend_p2/test_fullaccept_frontend 模块级读旧面（旧面缺席收集红）、e18 品牌 token 旧面读未 present-only、skill_manifest/skill_share 旧面入口仍交按钮面；workflow 引 console-src 仍恰 ci.yml + first-run-e2e.yml 两件（回潮守卫在位，后者改验 ui2 跑绿需 CI 证据） |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2/3/5/6 未齐，十查证据不齐不硬删 |

十查逐项（本批证据）：动态路由观察中（双计数统一读法在位，
归零待观察期）；注册/反射部分（src 引用面 26 清单在位）；
配置未齐（env 33 文件待删除批同批移除）；插件/事件部分
（插件面清零守卫在位）；CSS 主题清零守卫在位；构建未齐
（Dockerfile/PS1/first-run-e2e 旧 Node 阶段待删除批，各
发布/诊断/诚实性/契约门已 ui2 必查）；外部兼容未齐（NSI
旧标志/升级签章待裁定）；Worker 部分（根 SW 注销策略删除
批定）；测试/打包未齐（四处同步守卫+各 tripwire 已锁）；
回滚已备（git 历史+回滚开关存续至删除批）。证据不齐，
本批不删树。

Teach 录制钩子（本批能做的先做）：后端 /v1/teach 全链与
ui2 草案待审链已真接、录制钮不造假；实查 DesktopController
record_hook 契约在位但生产 DesktopSessionService 建
controller 未传钩子，服务层断线。现 TeachService 按 owner
查进行中录制 + record_hook_for_owner（无录制如实丢弃、
停止后不喂、键入脱敏照旧），DesktopSessionService 注入/
默认惰性接线（仅 owner 归属会话喂 Teach、无 owner 不接，
session_status 明示 teach_hook_wired=接线非正在录制），
tests/test_fe30_teach_record_hook.py 证链。真机项如实登记：
Windows 机主真实输入钩子仓内无实现（无 SetWindowsHook/
pynput 类），仍待真机落地后接开始/停止录制，不冒充已录制。

未动固定名/staging/releases/latest，未正式发布，
enterprise/ee 未碰。

## 第三十一批片A 核查（基线 3b6718f8，分支 fe31/console）

防撞实测：基线 integration 3b6718f8（fe30 合并）；sparse
worktree YHD-fe31-console（.github/config/docs/frontend/
installer/packaging/scripts/sidecar/src/tests/ui2-clean/
ui2-workbench，旧两树缺席正验 present-only）。主树
YHD-fwire-merge 脏态 2958 处（启动时 2954，他线在动）、
`console/` 69 未暂存删除（68 D + 1 MD）、`console-src/` 12
已暂存修改，步1 未落定，不重复、不代提交、不碰主树。
196 旧 API 不批量删。

实测计数（改前 git grep 3b6718f8，排除两树）：console/
跟踪 69、console-src/ 跟踪 106、树外含 `console/` 文件 195、
tests 含 `console-src|console/` 55、src 同针 26、
JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY 引用 33 文件，
与 fe29/fe30 全同。本批改动文件改前均已在计数内、无新增
文件，改后计数不变（提交后复测登记于 JOURNAL-fe31），
无回潮。

| 步 | 状态 | 本批证据 / 交接 |
|---|---|---|
| 1 console/ 删除落定 | **未落定（实查收口）** | 主树脏态分类如上：69 删除未提交、基线仍跟踪 69；删除归主树他线，本批不重复不代提交 |
| 2 观察归零 | 观察中，不冒充归零 | legacy_console_observation 双计数（prefix/root_fallback）+ configured_entry/legacy_bundle_present/console_dist_configured/observation_started_at 唯一读法在位，api-usage 快照与 startup 双读者同源（守卫在位）；无实机观察积累证据，双归零待观察期或 Hughes 裁定不等归零 |
| 3 打包同步 | **原子批已执行** | 五处必备清单（diagnostics/Install-Jarvis.ps1/NSI/ISS/stage_payload）原子去 console 项 17→16，build_release NSIS fixture 同步；NSI 旧目录沿用与卸载守卫改 ui2 或旧 console 任一标志（旧安装识别保留、ui2-only 不挡卸载）；守卫 test_step3 改锁新口径。镜像/安装冒烟缺口如实登记：本机无 docker（镜像冷启跑不了）、Windows 安装器真机跑不了，证据面为清单五面一致性+诊断/哈希单测（哈希套件 sparse 缺 go-engine 二进制基线同败）；Dockerfile 旧 Node 阶段与 stage_payload 复制 console 入包仍保留至删树批（回滚面随包不变） |
| 4 升级契约 | **真缺口已修** | 签章主址 frontend-contract.json+ui2 指纹在位（fe30 前）；新洞：双面在位+只签 console 的旧签章放行未签章 ui2（默认入口）。现 ui2 在位即必签章 fail-closed，守卫 test_step4_ui2_present_must_be_signed_even_with_legacy 四态。旧址过渡镜像保留（旧校验器兼容），随删树批退役；老包升级兼容实测仍待真机/CI 证据 |
| 5 自改/自升门禁 | **版本真相源+自升门已迁** | relaxed_version_test 版本断言 console-src/package.json→frontend/package.json（2.0.2 与 pyproject 一致）；selfupgrade 前端门 console-src vitest/build→frontend typecheck/build:islands（frontend 无 test/build 脚本，旧门指向退役树）；守卫 test_step5_version_truth_and_selfupgrade_gate_frontend。selfmod 前端自改面扩到 ui2-clean/frontend 是安全裁定：方案登记——(a) 关闭前端自改面（删 PHASE1 console-src 白名单+commands，风险最低、自改只剩后端）或 (b) 改指 frontend/src+ui2-clean 并配 typecheck/build:islands 门（扩面须 Hughes/治理裁定）；本批按 Muse 权限不擅自扩面，守卫 test_step5 锁定不变，待裁定 |
| 6 CI/测试 | 前置推进，真缺口已修 | fe30 登记候选三处全修：test_w5_frontend_p2/test_fullaccept_frontend 模块级读旧面（收集期 FileNotFound 全红）改 present-only+ui2 必查等价钉（local-session 通道/voiceStatus 统一 request）；e18 品牌 token 旧面 present-only。同类复扫新修 test_pages35_migration 模块级读旧 registry 同改。下一候选：test_console_dist_contract/theme_source/invariants/oldconsole picker 等旧面专属套件（删树批同批删）、skill_manifest/skill_share 旧面入口交按钮面；workflow 引 console-src 仍恰 ci.yml+first-run-e2e.yml（回潮守卫在位，后者改验 ui2 跑绿需 CI 证据） |
| 7 资产 | 已执行（第五批） | 吉祥物原图 src/desktop/assets 在位 |
| 8 删树 | 未执行 | 前置 1/2 未齐（主树删除未落定、观察未归零）、selfmod 裁定未下、镜像/安装真机冒烟未跑，十查不齐不硬删 |

十查逐项（本批证据）：动态路由观察中（双计数统一读法，
归零待观察期）；注册/反射部分（src 26 清单在位）；配置
未齐（env 33 文件待删树批同批移除）；插件/事件部分
（清零守卫在位）；CSS 主题清零守卫在位；构建部分推进
（必备清单原子批已落，Dockerfile 旧 Node 阶段/first-run-e2e
待删树批+CI 证据）；外部兼容部分推进（NSI 任一标志识别、
签章 ui2 必签，老包升级实测待真机）；Worker 部分（根 SW
注销策略删树批定）；测试/打包部分推进（五面清单一致性
守卫+各 tripwire）；回滚已备（git 历史+回滚开关存续至
删树批）。证据不齐，本批不删树。未动固定名/staging/
releases/latest，未正式发布，enterprise/ee 未碰。

## 第三十二批核查（基线 8d13b9e7，分支 fe32/frontend-32）

步1仍未落定：主树 YHD-fwire-merge 脏态 3055 处、console-src
12 已暂存修改在位，不重复不代提交。步2观察中：双计数唯一
读法在位，无实机积累，不冒充归零。步8十查复扫：console
跟踪 69、console-src 跟踪 106、树外含 console-src 文件 98、
含 console/ 文件 168，前置未齐不硬删。adapter 守卫同步
370 键：宿主消费面含外置 host-settings.js（index-only 提取
漏 50 个 ops 键消费），370 唯一/零调用 0/未导出 0，fe30
census /v1/tasks/ 2→3、fe31 定义 420→426 同步。
selfmod 扩面实测推荐方案(a)关闭前端自改面：frontend/src
无作者样式文件（仅 ui2-clean monaco vendor css）、文案面仅
locales/en.json，ui2 作者源单文件 index.html；扩面(b)安全
收益近零，放 tsx 即触 40 个逻辑文件含凭据/权限面。删树批
删 PHASE1 console-src 白名单+commands，自改只剩后端；
裁定前守卫锁定现状（test_fe32）。未动固定名/staging/
releases/latest。

## patch3 分片1 十查余项续清（基线 b59abc0d，分支 patch3/console-ten-20261221）

Hughes 批准「批准所有 JARVIS 路线在仓库里继续 Git、构建、测试、合并，
大胆干」+「以后这些事情默认同意」。隔离 sparse worktree，旧两树
缺席正验 present-only。十查未全过，**不硬删 console/console-src**
（基线仍跟踪 69/106，步1 主树删除未落定不重复不代提交）。

真迁移（守卫 tests/test_patch3_console_ten.py 先红 9 项后绿）：
配置——部署显式指旧包清零：docker-compose.prod 改钉
JARVIS_UI2_DIR=/app/ui2-workbench（部署门禁登记同步迁移，
safe 规则 ui2_dir）、.env.example 占位换 ui2、launch_installed
钉 ui2+清残留旧包 env、cloud bundle serve.py 钉 ui2、冒烟清
回滚/旧包 env、升级探针 ui2 优先（legacy-only 沙箱才指旧包）；
env 引用面 33→29 文件上限守卫（含本守卫自身）。
插件/事件——出站披露改指 ui2-clean/index.html（经
/v1/network/egress 渲染登记表），egress 测试 ui2 必查+
旧页 present-only；selfupgrade staging node_modules junction
改指 frontend（前端门已改指 frontend，旧 junction 无消费方）。
测试/打包——stage_payload console present-only（默认缺席
ui2-only 可打包、显式 --console-dist 坏目录仍 fail-closed、
签章镜像/打印 ui2-only 不崩）；policy CI 守卫改钉
frontend-gates（旧断言在分片C 后已红）、主体清单/审批写路径
ui2 必查+旧页 present-only。
动态路由——非 GET/HEAD 命中 /console/* 也计数（观察盲区，
仍保 JSON 404）；归零证据仍待实机观察期，不冒充已归零。
注册/反射——src 旧面引用文件精确清单守卫（21 文件，只许缩；
egress/staging 本片迁出）。

十查逐项：动态路由观察中（计数盲区再修，归零待观察期或
Hughes 裁定）；注册/反射部分→清单守卫钉住（清除条件：清单
逐个清零）；配置部分推进（部署清零，运行时回滚 env 仍在，
清除条件：删树批同批移除 resolve 回滚面+余引用）；插件/事件
推进（披露/staging 迁出，清除条件：egress 登记随删树复核）；
CSS 主题清零守卫在位；构建推进（CI/打包 present-only，清除
条件：Dockerfile console COPY+stage 入包随删树批移除+镜像
冷启实测）；外部兼容部分（探针 ui2 优先、NSI 任一标志、签章
ui2 必签，清除条件：老包升级真机/CI 实测）；Worker 根 SW
注销策略已定（分片C）；测试/打包部分（清除条件：旧面专属
套件随删树批删、其余逐个 present-only/ui2 必查）；回滚已备
（git 历史+回滚开关存续至删树批）。未动固定名/staging/
releases/latest，enterprise/ee 未碰，未合并 integration。

## patch-zero 分片1 console 退役（基线 7399d362，分支 patch-zero/s1-console-20261221）

Hughes 批准大胆干、默认同意。隔离 sparse worktree（旧两树缺席
正验 present-only），主树脏态未碰，未动固定名/staging/releases/
latest，enterprise/ee 未碰。十查未全过，**不硬删 console/
console-src**（基线仍跟踪 69/106）。

步1 落定方案（定版，不再悬置）：主树他线 69 文件未提交删除
**不采纳、不代提交**——未经观察门与十查的删除不落定；删除批
为单一原子批，前置门全齐后一次执行：① deletion_gate ready
（满 30 天观察窗 + 旧包在位 + 双归零）或 Hughes 裁定不等归零；
② 老包升级/安装真机或 CI 冒烟证据；③ 同批删除集 = console/
69 + console-src/106 + Dockerfile COPY console 行 + stage_payload
console present-only 面 + JARVIS_CONSOLE_DIST 解析面与余引用 +
旧面专属测试套件 + FRONTEND-CANON §1–§3 护栏与签章旧址镜像；
④ /console/* 改诚实 404（保留计数一版）或 308 根路径，删除批
裁定；⑤ 回滚只剩 git 历史（运行时回滚 env 本片已移除）。

本片真删/真改（守卫 tests/test_patch_zero_s1_console.py 先红
5 项后绿）：
- 回滚 env 移除：resolve_default_entry 恒 ui2，残留
  JARVIS_DEFAULT_ENTRY=console 只警告 + 观察
  rollback_env_configured 可见、绝不生效；root 候选恒 ui2 优先。
  桌面 service/smoke/audit 三处已无消费方的 env 引用真删，
  env 引用文件 29→26（跟踪文件；含新守卫 27，patch3 上限同步）。
- 观察计数全路径：三条命中路径（旧前缀 GET/非 GET、根回落）
  收敛唯一计数点 _record_legacy_hit；读数含分面+total 调用
  次数、internal/external 引用、client_versions 分桶（显式头
  > UA Jarvis/x.y > unknown，上限 32 桶）、last_hit_at/surface/
  method/path/client_version；startup 与 api-usage 双读者同源
  自动带新字段（provider 唯一读法不变）。
- 离线未知不算零：deletion_gate 四态 unknown_offline（未挂载/
  旧包缺席）/blocked_hits/blocked_window（<30 天）/ready；
  offline_unknown 明示，零命中不再冒充可删。
- 用户面旧树引用真删：无产物 404/资产缺失提示不再指
  console-src stage 构建，改指 JARVIS_UI2_DIR。

十查逐项：动态路由推进（全路径计数+删除门，归零待观察期）；
注册/反射部分（src 21 文件清单守卫不变）；配置推进（回滚 env
移除，JARVIS_CONSOLE_DIST 余面随删除批）；插件/事件清零守卫
在位；CSS 主题清零守卫在位；构建推进（CI 零旧树引用守卫在位，
Dockerfile COPY 随删除批+镜像冷启实测）；外部兼容部分（探针
ui2 优先、NSI 任一标志、签章 ui2 必签，老包真机待测）；Worker
根 SW 注销策略已定；测试/打包部分（present-only，旧面专属套件
随删除批删）；回滚已备且收敛为 git 历史（运行时开关已删）。
剩余清除条件即步1 方案①②：观察满窗双归零或 Hughes 裁定 +
老包真机/CI 证据，之后原子删除批。

## B5 分片C 十查余项 + B09 guarded 前置（基线 c13505f77，分支 patch/b5c-console-restic-20261223）

十查未全过，**不硬删 console/console-src**（基线仍跟踪 69/106）。
真缺口已修：观察计数此前只活在进程内存，重启清零重计 30 天窗、
重启前命中遗忘，双归零证据结构性不可达。现观察账本持久化
（`JARVIS_LEGACY_CONSOLE_OBSERVATION_FILE` 显式文件优先，否则
`JARVIS_DATA_DIR/legacy-console-observation.json`；原子写、写前
重读合并计数取大/起点取早防多进程互覆）；账本损坏/不可写删除门
fail-closed（`observation_ledger_unreadable`，绝不读作零）；无账本
路径仅内存时满窗零命中也不 ready（`blocked_unpersisted`）。
`legacy_console_observation` 新增 `observation_persisted` /
`observation_ledger_error`，startup/api-usage 双读者同源自动带出。

证据清单自动化：`scripts/b5_console_restic_evidence.py` 实探十查
（计数/引用面/env/插件/CSS/构建/Worker/测试打包/回滚）+ B09
restic 去 guarded 前置（manifest 钉版、12 面 parity、正式包、
Windows 真机），外部证据文件校验 kind/commit 与 HEAD 全等/
新鲜度/result/detail，观察导出另验 deletion_gate.ready+双归零+
持久+满窗；缺证据恒 blocked、退出码 2，绝不造假绿。当前实测
blocked 项：动态路由观察（待实机满窗导出）、构建（Dockerfile COPY
console + first-run-e2e 仍建 console-src，随删除批）、外部兼容
（老包升级真机/CI 证据待录）、B09 正式包真打 + Windows 真机。

B09 表面缺口同片补齐：`packaging/PAYLOAD-CONTENT.md` 增 restic
随包行（此前整面缺席）；`packaging/smoke_payload.py` 增
`_restic_check` 冒烟门（manifest 钉版 0.20.0 + runtime-restic
在位，Windows 真跑 `restic.exe version` 认版，跨平台如实登记
未执行）。formal_package_built 仍如实 false，不去 guarded。
未动固定名/staging/releases/latest，enterprise/ee 未碰，未改界面。
