# 真后端切换预演准备（还账第一批，2026-12-29）

Hughes 令：还账第一批立刻推进，不要只画地图。本文件是可执行预演方案 + 实测证据；切换本身等 CI 全绿（没绿不进下一步），本批绝不切换常驻、绝不读密钥值、绝不碰 Hughes 数据。

## 1. 常驻网关实测（只读，2026-12-29 08:50 PST 前后）

- 监听：127.0.0.1:19052，python 进程（supervisor resident-obs-gateway 守护，ensure 脚本 `~/workspace/jarvis-2.0-programme/resident-obs-20261223/ensure-resident-gateway.sh`，cron watchdog 15 分钟）。
- 健康端点：`GET /v1/health` = 200，status=degraded（部分可用），version 2.0.2，commit 1254ec5a0（2026-12-27 构建），api_contract 1。
- 降级原因：缺 rouge-score、sacrebleu、tantivy（均 blocks_readiness=false，知识库全文检索降级 FTS5）；ai_provider=mock（模拟模式，不产生真实模型调用）；dual_engine_sidecar=healthy。
- 根路径 `/`、`/health`、`/healthz` = 404 CONSOLE_NOT_BUILT（未设 JARVIS_UI2_DIR，工作台界面没挂在常驻上）；`/v1/system/health` = 401（需令牌）。
- 树：`~/workspace/YHD-resident-obs-20261223`（68M），commit 是 integration 祖先，落后 integration 1618 个提交（实测 rev-list 计数）。
- 数据：`~/workspace/jarvis-2.0-programme/resident-obs-20261223/data` 88M（含 audit_store.db 及备份、account_usage.sqlite3 等；只列路径大小，未读内容）；logs 5.3M，death-reports 5.1M，supervisor-state 24K。
- 启动定式（ensure 脚本实测）：`PYTHONPATH=$TREE JARVIS_ENV=development HOST=127.0.0.1 PORT=19052 JARVIS_DATA_DIR=$OBS/data LIUHAO_DATA_DIR=$OBS/data JARVIS_LOG_DIR=$OBS/logs AUDIT_DB_PATH=$OBS/data/audit_store.db JARVIS_PORT_AUTO_SWITCH=0` + process_supervisor supervise。注意 PYTHONPATH 必须含树根（error_types.py 在仓库根，src/knowledge/embedding.py 裸 import 它；稀疏检出漏根 *.py 会 ModuleNotFoundError，本批预演首跑实测踩到，补 sparse 模式后过）。

## 2. 钉版规则（CI 绿版）

1. 钉版对象：公开仓 main 最新一轮 CI 全绿的那个 commit（全绿链接为证），不是本地 integration 头、不是旧绿。
2. 钉版记录：commit 全 sha + CI run 链接 + 钉版时间写入 journal；钉版后 integration 继续前进不影响预演，预演只认钉版。
3. 预演树：从钉版 commit 建独立 worktree（全检出或 sparse 必须含 /*.py、/src/、/sidecar/、/installer/、ui2 目录），绝不在常驻树上改。
4. 依赖：venv 按钉版 pyproject 建/验，缺失三件（rouge-score、sacrebleu、tantivy）要么装齐要么在检查表明确降级接受，不许假装齐。
5. 没绿不钉、没钉不预演切换、预演不过不切常驻。

## 3. 19053 预演口启动命令（隔离数据、无真密钥）

```bash
cd <钉版worktree>
mkdir -p /tmp/cutover-rehearsal/data /tmp/cutover-rehearsal/logs
PYTHONPATH=$PWD JARVIS_ENV=development HOST=127.0.0.1 PORT=19053 \
JARVIS_PORT_AUTO_SWITCH=0 PYTHONDONTWRITEBYTECODE=1 JARVIS_LAZY_ROUTES=true \
JARVIS_DATA_DIR=/tmp/cutover-rehearsal/data LIUHAO_DATA_DIR=/tmp/cutover-rehearsal/data \
JARVIS_LOG_DIR=/tmp/cutover-rehearsal/logs \
AUDIT_DB_PATH=/tmp/cutover-rehearsal/data/audit_store.db \
<venv>/bin/python -m src.gateway
# 健康：curl http://127.0.0.1:19053/v1/health  期望 200，commit=钉版
```

本批已按此命令在 integration 头 5beddf805 上隔离预演（证据见 journal）：首跑因 sparse 漏根文件失败，补齐后启动中，启动耗时受宿主负载影响（load 9-15 / 1.5 核），健康结果以 journal 终记为准。预演数据全在 /tmp，身份密钥在隔离数据目录自供给，未用常驻数据、未用真密钥。

带开关重跑实测（2026-12-29，integration 930ae6872 冷启动修复合入后，JARVIS_LAZY_ROUTES=true，load 约 9-14/1.5 核，nice 低负载）：首跑 sparse 漏 sidecar/ 致 lifespan 构建信息判定抛错、启动失败（已修：日志行失败不阻断启动；预演树 sparse 必须含 /sidecar/ 与 ui2-workbench，否则根路径 404 且 sidecar 缺席）。补 sidecar 后二跑：监听 206.3s、/v1/health 200 于 206.8s（commit=930ae6872，degraded：mock 模型+缺 rouge-score/sacrebleu/tantivy，双引擎 healthy）、延后路由补齐后 /v1/startup 200 于 216.5s、/v1/system/health 401（路由在）、根路径 404（ui2-workbench 未检出未挂载，如实）。健康先活成立，但监听前导入仍约 206s（模块导入+sidecar 启动超时重试），切换窗口须按此留足；总耗时未变。常驻 19052 全程 200 未动。

## 4. 备份清单（切换前，路径清单，不读值）

- 常驻数据目录整包：`~/workspace/jarvis-2.0-programme/resident-obs-20261223/data/`（88M，含 audit_store.db*、account_usage.sqlite3、api_usage_observation.db、a3s_state.json、backups/、backup.key——只打包不读值）
- 常驻日志与状态：同目录 `logs/`、`supervisor-state/`、`death-reports/`、`ensure-resident-gateway.sh`
- 常驻树版本记录：`~/workspace/YHD-resident-obs-20261223` 的 commit（1254ec5a0）+ 未提交改动清单（切换前实测）
- 密钥类文件：只列路径进清单、整包加密备份，绝不打开读值、绝不进公开仓
- 备份验证：打包后 sha256 清单 + 抽一个 db 做只读完整性检查（PRAGMA integrity_check 只读），验证不过不切换
- 备份落点：`~/workspace/jarvis-2.0-programme/cutover-backup-<日期>/`（不进公开仓）

## 5. 切换与回滚步骤

切换（CI 绿+预演过+备份验过，三门齐才执行，低负载窗口）：
1. 停 ensure watchdog 对 19052 的自动拉起（防切换中途抢拉旧版），记录停法。
2. 停 supervisor 常驻子进程，确认 19052 无监听。
3. 备份（第 4 节）并验证。
4. 钉版树以常驻定式在 19052 启动（数据目录指向常驻 data，JARVIS_UI2_DIR 指向钉版 ui2 工作台目录）。
5. 健康检查：/v1/health 200 且 commit=钉版；根路径出工作台；逐项跑第 6 节检查表。
6. 恢复 watchdog（ensure 脚本树路径更新为钉版树），观察一个 cron 周期。

回滚（任一检查不过）：
1. 停钉版进程，确认 19052 无监听。
2. 数据目录恢复备份包（或切回备份前快照），sha256 核对。
3. 旧树 1254ec5a0 以原定式重启 19052，/v1/health 200 且 commit=1254ec5a0。
4. watchdog 恢复原脚本；journal 记录回滚原因，修好再预演，不硬切第二次。

## 6. 连通检查表（工作台连真后端，逐项真证据）

- [ ] /v1/health 200，commit=钉版，status 非 degraded 或降级项逐项有接受记录
- [ ] 工作台从网关根路径打开（不再 CONSOLE_NOT_BUILT），双端截图
- [ ] 管家行显示真后端数据（不再本机计数）：任选三个管家，数字与后端接口返回一致
- [ ] 未连接计数变真状态：抽查十处「未连接」，与后端真实连接状态一致，不假装已连
- [ ] 左栏员工/Space 出真数据（空列表也是真空，不造假人）
- [ ] 组织架构实景：真 Bot/空间关系渲染，无真数据时诚实空态
- [ ] 聊天真发一条、真回复（模型未连时诚实报未连，不 mock 冒充）
- [ ] 重启网关后数据还在（持久化真证）
- [ ] 健康证截图+接口原文落 journal，嘲讽总账同根条目凭此划账

## 7. 嘲讽（60 法，每完成必带）

法1：常驻落后 1618 个提交、mock 模型、根路径 404、degraded——老四条（CI 红/真后端没接/Windows 没验/正式包没有）全欠，预演准备不算还。
法2：人家装上真跑真连，贾维斯工作台数据还住浏览器，管家 312 未连接 307。
法29：贸易只是其中要干的活，与订机票陪聊天同级，哪件都没真接通。
还账标准：CI 全绿链接 + 钉版预演健康 200 + 切换后检查表逐项真证据，三样齐才划账。

## 8. 施工队天花板七帽自审（Hughes 定版 2026-12-29）

七帽同戴，交活前逐帽过一遍本批：
1. 主人分身：Hughes 要的是真后端连上，不是方案纸。本批只到预演准备，连上日期挂墙（第 9 节），没连上不算交活。
2. 对手作者附体：人家装上真跑；我们常驻落后 1618 提交、mock 模型、预演启动数分钟未监听——启动慢本身是缺陷证据，切换窗口必须按实测启动耗时留足，不许按想象排期。
3. 证据法官自审：本文件每个数字都有实测出处（health 原文、rev-list 计数、du 大小、日志原文）；预演健康未 200 就写未 200，不拿 gateway.port 已写冒充已监听。
4. 一年后维护者：命令、路径、定式全写死在本文件，sparse 漏根文件坑已记录；一年后照此能复现，不靠记忆。
5. 红队攻击者：切换最危险三处——watchdog 抢拉旧版、数据目录恢复错版、密钥进公开仓；第 5 节已逐项设防（停 watchdog、sha256 核对、密钥只列路径）。
6. 付费客户：付了钱看到 degraded+mock+404 会退钱；检查表第 6 节逐项真证据才算交付，降级项要么装齐要么明说。
7. 路边野狗：不懂技术只看结果——工作台打开有没有真数据。今天没有，欠着。

交活前自嘲清单（本批）：方案写了≠连上；预演没健康≠预演过；常驻 degraded mock；启动慢；老四条全欠；管家 312 未连接 307 一个没少。

随机盲抽自验（本批执行，抽中三项实测复核）：
- 抽「常驻落后 1618 提交」→ rev-list 复算（见 journal 终记）。
- 抽「/v1/health degraded mock」→ 重启后常驻恢复再测（见 journal 终记）。
- 抽「备份清单 data 88M」→ du 复算（见 journal 终记）。
盲抽不过，整批不交。

## 9. 承诺登记（挂墙到期日）

| 承诺 | 到期日 | 证据标准 | 状态 |
|---|---|---|---|
| CI 全绿链接 | 估计 2026-12-30 至 2027-01-01（ci-watch 修红中） | 公开仓 main 全绿 run 链接 | 欠 |
| 工作台连上真后端 | **估计 2026-12-31 至 2027-01-02** | 第 6 节检查表逐项真证据+截图 | 欠 |
| 预演 19053 健康 200 | 钉版后 1 天内 | /v1/health 200 且 commit=钉版 | 欠（本批 integration 头预演启动数分钟未监听，见 journal） |

到期未兑现：当天向 Hughes 报红、更新估计与根因，不许悄悄过期。估计不是承诺日期的借口，是挂墙的账。
