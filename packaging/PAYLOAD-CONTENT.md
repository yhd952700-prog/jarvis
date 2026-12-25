# 安装包内容清单（Windows）

> 清单由 `packaging/stage_payload.py` 生成；每次构建的实际结果以
> `dist/payload/manifest.json` 为准（含发行包版本、文件数、体积）。
> 本轮实测（交付面修复后）：**11,347 个文件 / 165.5 MB**（未压缩 payload）。
> 安装后为 10,502 个文件 / 170,666,366 字节（0.1.0 交付包实测）；体积随版本变化，
> 最终构建一律以 `manifest.json` 的 `file_count`/`size_mb` 为准。

## 目录布局

```
D:\Jarvis\                    程序目录（升级时整体替换，不含用户数据）
│                             D 盘不可用 → %LOCALAPPDATA%\Programs\Jarvis
├─ runtime\                  离线 CPython 3.12 运行时 + 第三方发行包（含 tcl/tk 数据）
├─ sidecar\                  双引擎 Node sidecar（零 npm 依赖，入口 src\server.ts）
├─ runtime-node\             钉版 Node 24.24.0 运行时（node.exe + 官方 LICENSE）
├─ packaging\dual-engine-manifest.json  双引擎钉版/升级/回滚清单
├─ compliance\DUAL-ENGINE-SBOM.json     双引擎 SBOM 登记（bundled）
├─ src\                      网关 / 内核源码（含 src\desktop 托盘模块）
├─ config\                   配置模板（已剔除凭据与私钥）
├─ scripts\                  启动器 / 首次运行向导 / 身份注册 / 桌面托盘入口
├─ licenses\                 OpenSSL / libffi / SQLite / Tcl-Tk / MSVC / React / pywin32 许可证文本
├─ capability-registry.yaml
├─ error_types.py
├─ THIRD-PARTY-NOTICES.txt   第三方软件清单与许可证索引
├─ assets\jarvis.ico
├─ Jarvis.bat                命令行排障入口（需显式 --console；失败时 pause 留住窗口），不是快捷方式目标
├─ START-HERE.txt
└─ data-dir.txt               安装器写入的实际数据目录（UTF-8 带 BOM）

D:\JarvisData\                用户数据（卸载默认保留）
│                             D 盘不可用 → %LOCALAPPDATA%\Jarvis\data
│                             实际位置以程序目录 data-dir.txt 为准
├─ config\                    human_identities.json / auth_secrets.json / app.env / integrity.key
├─ data\                      model_registry.sqlite3 / model_config.key
├─ workspace\                 员工、目标、项目、工作区文件、JWT 吊销库
├─ conversation_store.db
├─ audit_store.db
└─ logs\
```

> 桌面 / 开始菜单快捷方式与安装完成页「立即启动」的目标是
> `runtime\pythonw.exe` + `scripts\jarvis_desktop.py app`（见 `installer\jarvis.iss`
> 的 `[Icons]` / `[Run]`），不是 `Jarvis.bat`；即便命令行里出现 `--open-browser`
> （历史参数）也不会切换到浏览器模式，网页模式一律用 `--web`。`Jarvis.bat` 只作命令行排障入口。

## 包含 ✅

| 内容 | 说明 |
| --- | --- |
| Python 3.12 运行时 | 构建机的完整 CPython 安装（标准库 + DLL），收件人无需装 Python |
| 双引擎 Node sidecar | `sidecar/`（零 npm 第三方依赖）+ `runtime-node/` 钉版 Node 24.24.0（Rakazo ^24.24；构建时由 `JARVIS_NODE_RUNTIME_DIR`/`packaging/node-runtime/` 暂存官方发行目录，`stage_payload.copy_sidecar` 以 manifest official_sha256 哈希门校验暂存 node.exe 为官方 win-x64 本体（非 exe 靠 --version 字符串冒充一律拒绝）、LICENSE 官方哈希门（CRLF 归一化等价）、sidecar payload 完整性门（源非测试全集 330 文件，含 agent-cli-judgement.ts、memory-cli-judgement.ts、path-rewrite-judgement.ts、skill-binding-judgement.ts、rss-subscription-judgement.ts、correction-rules-judgement.ts、life-health-remind-judgement.ts、supplier-compare-judgement.ts、intel-report-judgement.ts、model-registry-judgement.ts、ai-distill-retrieval-judgement.ts、reasoning-chain-of-thought-judgement.ts、reasoning-deductive-judgement.ts、image-format-judgement.ts、desktop-firewall-judgement.ts、desktop-about-judgement.ts、audio-metadata-judgement.ts、midi-judgement.ts、ingest-job-judgement.ts、event-json-safe-judgement.ts、signal-coalesce-judgement.ts、kernels-registry-lookup-judgement.ts、kernels-init-shutdown-judgement.ts、kernels-transition-judgement.ts、kernels-drive-all-judgement.ts、kernels-snapshot-judgement.ts、kernels-lifecycle-judgement.ts、alerts-list-judgement.ts、owner-summary-judgement.ts、competitor-watch-judgement.ts、invoice-fields-judgement.ts、intel-recommend-intent-judgement.ts、intel-evaluate-plan-judgement.ts、phishing-judgement.ts、context-budget-judgement.ts、intel-decision-judgement.ts、life-trips-judgement.ts、cost-routing-judgement.ts、avatar-id-judgement.ts、no-window-flags-judgement.ts、listener-remove-judgement.ts、alert-sinks-judgement.ts、stop-log-judgement.ts、window-icon-judgement.ts、tray-icons-judgement.ts、upgrade-version-judgement.ts、html-text-judgement.ts、link-header-judgement.ts、web-extract-judgement.ts、center-status-judgement.ts、iso-time-judgement.ts、artifacts-cli-judgement.ts、search-tokens-judgement.ts、correction-judgement.ts、build-info-judgement.ts、dependency-probe-judgement.ts、sqlite-no-mmap-judgement.ts、pid-probe-judgement.ts、system-metrics-judgement.ts、dead-letter-judgement.ts、percentile-judgement.ts、chunking-judgement.ts、text-decode-judgement.ts、life-care-judgement.ts、voice-turns-judgement.ts、business-card-judgement.ts、survey-analysis-judgement.ts、feature-flags-judgement.ts、text-table-judgement.ts、resumable-upload-judgement.ts、image-batch-judgement.ts/graph-summary-judgement.ts/market-intel-judgement.ts/skill-library-judgement.ts/activity-rows-judgement.ts/computer-status-judgement.ts/connections-status-judgement.ts/team-reconcile-judgement.ts/adapter-catalog-judgement.ts/collab-edit-judgement.ts/edge-readiness-judgement.ts/topo-sort-judgement.ts/data-report-judgement.ts/data-anomaly-judgement.ts/life-study-judgement.ts/office-doc-comments-judgement.ts/office-meeting-judgement.ts/office-scheduling-judgement.ts/causal-world-judgement.ts/dr-readiness-judgement.ts/semver-judgement.ts/disk-full-judgement.ts/capacity-budget-judgement.ts/canary-gate-judgement.ts/multipart-form-judgement.ts/date-shape-judgement.ts/pkce-verifier-judgement.ts/csv-guard-judgement.ts/byte-format-judgement.ts/builtin-wrapper-judgement.ts/deep-research-tool-judgement.ts/plugin-tool-judgement.ts/media-tool-judgement.ts/research-tool-judgement.ts/code-runner-judgement.ts/file-tool-judgement.ts/name-clean-judgement.ts/skill-frontmatter-judgement.ts/brand-judgement.ts/session-lifecycle-judgement.ts/budget-policy.ts/account-email.ts/member-policy.ts/message-pages.ts/skill-draft.ts/skill-package-plan.ts/workflow-definition.ts/natural-schedule.ts/reminder-time.ts/bot-patrol.ts/audit-reconcile.ts/data-retention.ts/job.ts/knowledge-abstention.ts/license-assessment.ts/version-change.ts/intel-proposal.ts/probation-gate.ts/intel-capability.ts/vendor-preset.ts/series-forecast.ts/descriptive-stats.ts/artifact-report.ts/rate-judgement.ts/evaluation-metrics.ts/agreement-metrics.ts/ops-token-report.ts/evaluation-report.ts/fleet-status.ts/radar-assessment.ts/cost-anomaly.ts/sizing-estimate.ts/l10k-benchmark.ts/planner-contract.ts/key-limit.ts/governance-dispatch.ts/automation-gate.ts/resource-steward.ts/retention-policy.ts/retention-planning.ts/avatar-presentation.ts/update-channel.ts/update-policy.ts/release-record.ts/compat-matrix.ts/support-ticket.ts/plugin-migration.ts/twa-status.ts/voice-settings.ts/goal-notify.ts/push-ledger.ts/backend-d-status.ts/ops-overview.ts/daily-summary.ts/balance-alerts.ts/search-fusion.ts/evidence-chain.ts/dashboard-analytics.ts/usage-grouping.ts/ledger-drilldown.ts/ops-activity.ts/ops-guard.ts/ops-fleet.ts/rss-status.ts/connectivity-status.ts/reasoning-params.ts/model-pick.ts/routing-quality.ts/verification-verdict.ts/roster-payload.ts/local-model.ts/status-render.ts/health-judgement.ts/benchmark-judgement.ts/layout-ratios.ts/knowledge-gate.ts/verification-checklist.ts/delegation-registry.ts/golden-gate.ts/alert-rule.ts/deletion-proof.ts/breach-window.ts/selfupgrade-state.ts/backup-retention.ts/console-contract.ts/selfmod-evidence.ts/subtitle-segments.ts/safe-name.ts/notify-shorten.ts/briefing-speech.ts/utf16-slice.ts/assignment-select.ts/aggregate-result.ts/skill-usage.ts/skill-manifest.ts/economy-billing.ts/usage-report.ts/forecast-presentation.ts/scenario-defaults.ts/anomaly-thresholds.ts/task-dimensions.ts/usage-spend.ts/evaluation-aggregate.ts/memory-sleep.ts/death-diagnosis.ts/teach-draft.ts/log-cluster.ts/contract-expiry.ts/inbox-triage.ts/ledger-judgement.ts/runtime/runtime-contract.ts/offline-status.ts/chat-nav.ts/owner-entries.ts/plugin-list.ts/meeting-link.ts/project-summary.ts/connect-apps-summary.ts/employee-quality.ts/team-summary.ts/upstream-error.ts/file-classify.ts/model-failure-judgement.ts/difficulty-judgement.ts/perception-judgement.ts/rebuttal-judgement.ts/routine-config-judgement.ts/office-layout-judgement.ts/registry-field-judgement.ts/scenario-validation-judgement.ts/org-snapshot-judgement.ts/seo-structure-judgement.ts/org-template-judgement.ts/skill-dependency-judgement.ts/skill-record-judgement.ts/intel-budget-judgement.ts/system-jobs-judgement.ts/skill-draft-review-judgement.ts 等全部 TS 核心，源文件形态精确为登记根文件 + src/**/*.ts、静态导入图只许 node: 内置（逃逸面除外）与 src 内非测试 .ts），缺失/不符中止出包）；`sidecar/src/server.ts`、`go-engine/bin/jarvis-go-engine.exe`、`runtime-node/node.exe`、`runtime-node/LICENSE`、`packaging/dual-engine-manifest.json`、`compliance/DUAL-ENGINE-SBOM.json` 已入 17 项必备文件清单（diagnostics/Install-Jarvis.ps1/NSI/stage_payload 装后四处同步，第八批 C）。总 SBOM/NOTICES 已并入双引擎组件（NOTICES 第 8 节）；manifest bundling.payload_paths 六项（sidecar/、go-engine/bin/jarvis-go-engine.exe、runtime-node/node.exe、runtime-node/LICENSE、packaging/dual-engine-manifest.json、compliance/DUAL-ENGINE-SBOM.json）在 build 必备清单、make_release 升级包必备、verify_payload_clean 交付卫生门、windows CI payload 核查四面齐全（第七批 C 收敛，parity 测试钉死）。组装后完整性由 packaging/dual_engine_payload.py 单一校验复核（官方哈希 + manifest/SBOM 同源且无符号链接（含随包祖先目录）+ 重复 JSON 键拒绝 + SBOM 顶层/组件/文本形态精确与 manifest 版本/哈希/许可/来源对账 + LICENSE 全文哈希 + manifest 校验器复核 + sidecar 整集与源逐字节一致/形态白名单/零测试泄漏/零 node_modules/零非普通文件/package.json 键集精确/.nvmrc 钉版对账 + runtime-node 恰两件无子目录无非普通文件），stage_payload 复制后（复用树目录/目标文件符号链接拒绝、不写穿树外，源 Windows 非法/碰撞路径与空目录/非普通文件拒绝，tsconfig/NOTICE 静态登记件精确，SBOM 组件登记形态/家族许可/date 精确，manifest formal_package_built 如实 false/staged_by 精确/health timeout 上下界，第十四批 C；导入图/形态精确/外层大小写变体/硬链接/NFC-NFD 碰撞/SBOM 组件字段类型精确，第十五批 C；注释/转义/查询说明符与 eval/Function 动态代码逃逸拒绝、随包核心自 server.ts 可达（登记 test-only 除外）、NOTICE 逐核心归属在位、SBOM 组件名重名/paths 相对/ported_into 目标存在/node 专属键精确、随包文件大小上限、尾点尾空格变体与保留名 stem 空格、深嵌套 JSON 登记拒绝，stage 探测树同门复核 SBOM 登记、payload 根链接与畸形暂存件拒绝，第十六批 C；行注释/异形说明符导入与注释夹动态代码、globalThis[eval]/constructor.constructor/process.binding、node:module/https/http2/repl 逃逸面拒绝，SBOM 组件身份/家族/enterprise-ee 路径/未来日期精确且 append 集与总 SBOM 逐件对账，packaging/compliance 精确集（prev 清单过校验器）与组装门 app 根链接拒绝，manifest Node/sidecar 精确钉版，第十七批 C；eval/Function 值形态/可选调用/标签模板/Unicode 转义标识符、globalThis/process 方括号拼接、任意 .constructor/WebAssembly/Reflect 逃逸与 node:wasi/sqlite/v8/sea/test 等逃逸内置拒绝，SBOM 组件身份集精确钉版（协调漂移双过通道关闭），第十八批 C；Go 引擎 win-amd64 二进制暂存 PE 形态门/组装精确集/CI 编译+hello 冒烟/SBOM 身份增登记，第十九批 C）、smoke_payload 核心门、verify_payload_clean、make_release 升级包与 windows CI artifact 核查（sidecar 内容哈希 + LICENSE 与暂存官方件同源且直核 manifest 官方哈希、暂存时 LICENSE 官方哈希门、runtime-node 相对路径精确集）共用（第九至十九批 C）。bundled 为入包登记，未打正式安装包、Windows 真机/CI 实跑未验 || 第三方依赖 | 按网关/桌面壳真实 import 图命中的发行包（数量以构建日志为准；清单见安装目录 `THIRD-PARTY-NOTICES.txt`，由 `packaging/third_party_notices.py` 按实装现场生成；含 cryptography、pydantic、uvicorn、**pywin32** 等） |
| 增量备份 restic | `runtime-restic/restic.exe` + `runtime-restic/LICENSE` + `packaging/restic-manifest.json`：restic 0.20.0（BSD-2-Clause）钉版随包，构建时 `stage_payload.copy_restic` 按 manifest 官方 sha256 fail-closed 校验官方归档后解出单 exe，缺失/不符中止出包；运行期 `src/backup/restic_engine.py` 优先认随包 exe，未随包/未安装时如实报未安装、增量备份不启用。formal_package_built 如实 false（未打正式包、Windows 真机未验，B09 guarded） |
| 电脑控制 agent-desktop | `runtime-agent-desktop/agent-desktop.exe` + `runtime-agent-desktop/LICENSE` + `packaging/agent-desktop-manifest.json`：agent-desktop 1.4.1（Apache-2.0）钉版随包，构建时 workflow 以 `packaging/fetch_agent_desktop.py` 下载官方归档并 sha256 校验暂存，`stage_payload.copy_agent_desktop` 按 manifest 归档与 exe 双 sha256 fail-closed 校验后解出单 exe，缺失/不符中止出包；清单同为 packaging 精确集登记件（ci-am 2026-12-23）。上游 exe 未做 Authenticode 签名如实登记 signed=false，正式包签名待 Hughes 证书决策 |
| 桌面壳与托盘 | `src\desktop\**`、`scripts\jarvis_desktop.py`，以及 tkinter + `tcl/tk8.6` 数据目录（托盘与状态窗口依赖） |
| 驾驶舱静态产物 | `npm run build` 输出，单端口由网关直接服务 |
| 首次运行向导 | 建管理员、选 Provider、连通性自检 |
| 身份 / 密钥生成逻辑 | 首次启动在**用户数据目录**生成 JWT 密钥与身份完整性密钥 |
| 安装器 | 桌面/开始菜单快捷方式、版本升级、卸载保留数据选项 |
| 第三方许可证 | `THIRD-PARTY-NOTICES.txt` + `licenses\`（OpenSSL、libffi、SQLite、Tcl/Tk、MSVC、React、pywin32） |

## 不包含 ❌

| 内容 | 原因 / 替代方案 |
| --- | --- |
| **任何模型权重** | 体积与许可证。首次向导三选一：本机 Ollama（自行 `ollama pull`，约 2GB）、OpenAI 兼容云 API Key、或 `0) 跳过`（之后在模型管理补） |
| **任何密钥 / 凭据** | `config/auth_secrets.json`、`config/human_identities.json`、`external_anchor/anchor_key.pem`、`docker.env`、`*.pem`、`*.key` 在组装阶段被显式剔除；构建脚本还会做二次泄漏检查，命中即中止 |
| **源码仓库的 `.env`** | 不进包；安装版在 `data/config/app.env` 首次生成 |
| 开发/测试依赖 | pytest、ruff、mypy、semgrep 等不随包 |
| Docker / 数据库服务 | 安装版是单机单进程 + SQLite，不依赖 Docker/Postgres |
| 代码签名 | 项目自签名（`CN=LIUHAO GLOBAL`）；安装不自动导入信任，主动运行独立测试证书工具确认后才导入当前用户存储，但 SmartScreen 仍按未签名处理，可能提示「未知发布者」 |

## 与仓库便携包的区别

仓库里 `scripts/build_cloud_bundle.py --portable` 产出的是「需要用户自备 Python」的
便携目录；本安装包在此基础上多做了三件事：

1. 自带离线 Python 运行时与依赖，双击即用；
2. 程序目录与用户数据目录分离（`app\` vs `data\`）；
3. Inno Setup 安装器（快捷方式、升级、卸载数据保留策略）。

## 升级发布包（与安装包不同）

`dist\release\jarvis-<版本>.zip` 是升级器用的**安装树整包**（make_release
APP_TREE 口径）：含 `src/`、`config/`、`scripts/`、`ui2-workbench/`、
双引擎 `sidecar/` + `runtime-node/`（钉版 node.exe + LICENSE）、`packaging/`
（含 dual-engine-manifest.json）、`compliance/`（含 DUAL-ENGINE-SBOM.json）、
`assets/`、白名单 `docs/`、`pyproject.toml`、`requirements.txt`、
`oss-registry.yaml` 与包根 `JARVIS_RELEASE.json`；不含 Python 运行时、
用户数据与任何密钥。升级必备面含 manifest payload 六项，缺一不产出。
同目录的 `JARVIS_RELEASE.json` 是发布清单（整包 SHA256 + 字节数），
规范见 [docs/self-upgrade.md](../docs/self-upgrade.md) §2.2。

本轮打包扫描：运行文件命中 0（0.1.1 曾命中 2 处；本轮修掉了
`scripts/collect_diagnostics.bat` 的 `.venv\Scripts` 兜底，`src/plugins/registry.py`、
`src/workflow/checkpoint.py` 的默认落盘路径此前已改为按 `JARVIS_WORKSPACE_ROOT` / 仓库
`data` 解析）；`docs/` 中的历史开发机链接单独归类（本轮 490 个文档文件命中），
不影响安装与升级，详见 `dist\release\dev-path-report.txt`。

## JARVIS 2.0 工作台（2026-12-17 打包盘点补齐）
`ui2-workbench/`（index.html（adapter 内嵌，F-02 外置旧 fork 已删）+ rig/icons/sw.js，约 100 文件 / 4.7MB）随 payload、升级包一并分发，网关同源挂载 `/ui2`；`ui2-workbench/index.html` 已入 17 项必备文件清单（diagnostics/Install-Jarvis.ps1/NSI/stage_payload 四处同步）。index 唯一源为 `ui2-clean/index.html`，改源后跑 `ui2-clean/sync-workbench.py` 同步副本（F-01，禁手改副本）。此前 payload 只带旧 `console/`，安装版 `/ui2` 静默不挂载。单文件工作台由构建脚本同源生成到 `dist/installer/JARVIS-2.0-workbench-single-file.html` 并登记 SHA256SUMS；LGPL 材料复制到 `dist/release-gate/lgpl-sources/` 随交付归档。默认入口已切 ui2：桌面快捷方式开 `/` 直达 2.0 工作台（同源自动接真实后端；P0 调试残留门控后网关同源 `?live=0` 不再关回原型、桌面/手机切换条与原型徽标仅 standalone 单文件预览可见，正式版按视口宽度自动呈现）；旧 console 树已于 2026-12-24 删除（Hughes 裁定），`/console/` 前缀诚实 404，`/ui2/` 为同一工作台别名；ui2 目录缺失时 API-only 并记日志，不删任何 API。
