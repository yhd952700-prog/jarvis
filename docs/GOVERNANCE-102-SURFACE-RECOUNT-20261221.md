# 102 面 A/B/C 重数登记（2026-12-21，补丁清零分片3）

基线 integration/jarvis-2.0=7399d362。起点 A55/B13/C34=102
（REGISTRY-selfdev-audit-20261219 第二十九批，B16 转 A）。
本轮只重审原 B13 十三面，逐面按仓库实查 + 补丁清仓日志证据定级；
A=成熟开源唯一权威（guarded 含机制已接通、真机/正式包未验，如实标注）、
B=仍有成熟候选未清完（不报假零）、C=承重自研/非账语义（证据+复查触发）。
2026-12-21 计数 A57/B5/C40=102（A55+2、B13-8、C34+6）。
2026-12-23 B5 继续清零复审：B23 主表已并 Hub DB 且安装启动器
不再钉旧文件覆盖、B28 前端已迁账号面且旧 16 路由经观察零调用
+Hughes 批准真删，两面转 C（旧条目/旧文件一次性迁移承重，非
第二权威）；2026-12-23 计数 A57/B3/C42=102。
2026-12-24 复审重数（基线 integration=5321fe990 实查）：Hughes
「可以清掉」后 console/ + console-src/ 两树原子删除（335fdc389，
175 文件），ls-tree 实查两树 0 文件，ui2 唯一前端、/console/* 诚实
404、根 /sw.js 自注销、包装拒收 console/ 条目，守卫
test_old_console_removed 钉住；B19/B20 转 C（旧安装识别/清理与
diagnostics present-only 报告承重兼容，非第二前端权威）。新合并
复查无新重叠：连接/组织美化只改 frontend 岛源 + ui2-clean 并同步
ui2-workbench 生成物（同步产物非第二作者源）；文件隔离只改
workspace_root 唯一权威优先级；验证结论只投影任务账本不建第二存储。
当前计数 **A57/B1/C44=102**，剩余 B1 = B15。
2026-12-25 复核（基线 integration=ab96c32a5 实查）：计数维持
A57/B1/C44=102。console/console-src ls-tree 仍 0 文件；B15
activepieces-manifest 与 B09 restic-manifest formal_package_built
均实查 false，B09 guarded 同门不变。scripts 内 console-src
present-only 死分支已删（a11y_contrast 旧三面、i18n_coverage
旧核心文件/DICT 分支、check_docs_ui_terms 旧面读取、
freeze_checks 冻结源码旧面分支；守卫 test_patchA_102_present_
only_cleanup + repoint 四项同步）；check_docs_ui_terms 核查面
扩至 frontend/src islands，系统设置/模型管理已落地移出漂移
登记，余 4 词（我的员工/恢复码/下载恢复材料/成员与权限）用户
文档仍在用、门逐词报「文档词表须同步」不假绿，文档同步归
界面/文档负责人。承重兼容保留不删：audit_console_readability
旧包审计（legacy_console_present，审已装/远端旧包非仓库树）、
freeze_checks check_frontend_payload 旧 console payload 核查、
diagnostics/repair 旧安装 present-only 报告。B25 复查：
jarvis_routines（每用户例行文本清单）与 routines 调度表为
不同语义、非第二调度权威；B27 复查：dual_engine
DelegationRegistryClient 为客户端非第二登记表。

| 面 | 级 | 证据 | 清除条件/复查触发 |
|---|---|---|---|
| B08 | C | Pipecat 与现有语音唯一权威（src/voice session/turns/vad/providers/stt/tts/wake）整面重复；pyproject/requirements/src/voice 零 pipecat，oss-registry pipecat-ai used:no + BSD-2-Clause + 触发条件登记；守卫 test_patchzero_s3 | 全双工语音立项时复查：先 POC 证明不造第二语音权威才引入 |
| B09 | A | age 权威 pyrage（src/backup/age_crypto.py）；restic 0.20.0 BSD-2-Clause 官方 sha256 钉版 packaging/restic-manifest.json，stage_payload.copy_restic 校验 fail-closed 随包 runtime-restic/，运行期优先随包路径；guarded：formal_package_built=false 如实，正式包未打、Windows 真机未验 | 正式包真打 + Windows 真机备份/恢复验收后去 guarded 标注 |
| B15 | B | Activepieces 执行面已接通 POST execute 三级授权、不建第二 Workflow 引擎；piece runtime 已实跑、api-client 已重生；正式包带 runtime node_modules 机制已落地（packaging/activepieces-manifest.json 钉版 lock sha256/integrity，fetch_activepieces_runtime npm ci 暂存，stage_payload.copy_activepieces_runtime 按 lock 精确集校验 fail-closed 随包，必备清单 22 项五面同步，CI fetch 步在位；formal_package_built=false 如实） | 清除条件：正式包真打 + Windows 真机 piece 执行验收后转 A 复审 |
| B19 | C | console 旧树已删（2026-12-24 Hughes「可以清掉」，335fdc389 原子删除 console/ 69 + console-src/ 106 = 175 文件；2026-12-24 ls-tree 实查两树 0 文件）；ui2 唯一前端、/console/* 诚实 404、根 /sw.js 自注销清旧缓存、make_release 拒收 console/ 条目，守卫 test_old_console_removed 钉住防复活 | 旧安装识别/旧件清理与 diagnostics/repair present-only 旧面报告承重兼容不删；老包存量清零后复查删兼容面 |
| B20 | C | console-src 双源已随 B19 删除，作者源收敛 frontend 岛 + ui2-clean，ui2-workbench 为同步生成物（sync 双入口 md5 相等守卫）非第二作者源；scripts 内 console-src present-only 死分支已于 2026-12-25 删除（a11y/i18n/check_docs/freeze 源码门，守卫钉住）；承重兼容保留：旧包审计/payload 旧 console 核查/diagnostics present-only | 老包存量清零后复查删承重兼容面；禁新起第二前端作者源 |
| B21 | C | 唯一可决账 workflow_approvals（ai_gate/host_command 真并入、旧表迁入 DROP、不双写、引擎拒直批 409）；余4项逐项证实非账：pc claim 租约状态机同库 BEGIN IMMEDIATE 原子（拆账破 at-most-once）、agent 策略 PK 配置、sovereignty 内存短 TTL（落账即 fail-open）、站立规则非待决实例；行为守卫 test_patchzero_s3 四项 | pc claim 语义若将来有等价单账方案（同事务 claim+consume+指纹绑定）再议合并；其余三项非账不合并 |
| B22 | C | a2a PushHub 删自有注册表改内核 EventBus 单传输门面（push.* + pinned 槽）；avatar 单 kernel 订阅映射 push.*、删第二 PushHub 队列订阅；chat/gateway SSE 与 a2a WS 为总线之上运输面非第二总线 | 新事件通道立项时复查：只许挂 EventBus 单传输，禁新起总线 |
| B23 | C | 旧 /v1/models* 路由真删、Hub 等价面在位；凭证 vault 唯一材料、env 只作迁移源；custom presets/key_limits/ai_model_config 主表+meta 全并入 Hub DB 同库（2026-12-23）；安装启动器不再钉 JARVIS_MODEL_CONFIG_DB 旧文件覆盖、旧 data/model_registry.sqlite3 只钉为一次性迁移源（B5 继续清零守卫 test_b5_continue_b23_b28） | 旧文件迁移面承重不删：存量旧库行迁入后旧表 DROP、解不开密文保留 needs_reentry；旧部署清零后复查删迁移通道 |
| B25 | C | routines 表唯一 src/tasks/routines.py（全仓 CREATE TABLE routines 一处）、gateway 只 API、missed-run/调度判定 TS routines-schedule 唯一、cron 日历 croniter；守卫 test_b13s2 钉住，无第二调度权威可删 | 调度语义改版（多机/云）时复查 APScheduler 等候选 |
| B27 | A | DelegationRegistry 唯一 src/ai/delegation_registry.py（Hermes 移植模型 + TS 准入判定），orchestration/team_service/review 全经登记；守卫 test_b13s2 钉住，无第二登记表 | 委派语义扩面时守单登记表，禁第二派活面 |
| B28 | C | 连接归属单权威 DB、vault 只存材料；27 适配器契约核销+账号面等价齐；ui2/console/产物旧 connection-center 字面全零，观察 epoch 后零调用+Hughes 2026-12-23 批准，旧 /v1/connection-center 16 路由真删（ba08b141f）；引擎基座供账号面复用 | 旧条目 migrate_legacy_entries 迁移面承重不删（存量条目迁多账号）；服务商侧 OAuth 回调登记改址在目标机/服务商侧确认后复查 |
| B29 | C | 终端单权威守卫在案；真 PTY 与逐命令审批语义冲突（pywinpty 真机触发），xterm 呈现已 A；不造第二终端权威 | Windows 真机 pywinpty 实测 + 审批语义等价方案齐后复查 |
| B30 | C | legacy Space 自动回填接通；global_legacy 认领面承重（claim 可认领、30 天默认不可见、数据保留），员工旧名承重；不自动删 | Hughes 认领/退役裁定后另批清理，禁自动删除 |

剩余 B1 = B15，清除条件在表内，不报假零（正式包真打 + Windows
真机 piece 执行验收为真门，formal_package_built=false 实查在位）。
B09 guarded 同门（正式包 + 真机备份/恢复验收后去标注）。
守卫：tests/test_patchzero_s3_b21_b08b09_102.py 解析本表计数与算术，
B 面行缺清除条件即红。未动固定名工作台/staging/releases/latest，
enterprise/ee 未碰。

## 新增重叠扫描（2026-12-25，0de32a090..ab96c32a5，288 提交）

逐批扫账本锁/外部锚/outcome 投影/owner summary/capability·
security6·stock16 新路由/dual-engine 判定删除。结论：新路由仅
biz 25 + security6 15 + 草稿确认 3，无字面重复路径，判定/存储
均回既有库层；outcome 单权威 task_ledger.task_outcome；owner
summary 只读投影五源；dual-engine 283–299 共 17 判定 Python 旧
判定已删、无 Python fallback。发现并已修 3 处（先红后绿，守卫
tests/test_patch_recheckB_new_overlap.py）：approval_store 自写
锁+原子写改复用 common.atomic_write 唯一权威；retention_anchor
read-check-append 无跨进程锁可写出回退记录致锚文件永久 corrupt，
改 append_anchor_guarded 锁内完成；security6 状态损坏吞异常回
空+陈旧内存覆盖，改 fail-closed + txn 锁内重读。

登记未清（非第二权威，清除条件）：dual-engine judgement 客户端
模板 309 份各约 300 行（本轮新增 17）——抽共享基类须 parity/
契约测试不变，触发=专批重构；installer 数据根拒绝清单三面
（PS1/NSI/ISS）parity 守卫钉住——清除=打包期单清单生成三面；
JSON 账本 _load/_save/_txn 样板约 10 个 ai 模块各一份（均委托
common 事务）——清除=共享账本助手保各模块错误/形状口径，触发=
下次账本改动批；agent-core-callbacks 未接线（runtime-contract
登记、agent.step fail-closed）——清除=payload 闭包阻碍解除；
playlists SQLite 未走 connect_no_mmap（存量存储、biz 路由新
暴露）——清除=journal/mmap 口径专项核对后切换。102 计数不变
A57/B1/C44，B15 真门不变。

## 2026-12-26 复审（基线 integration=5b965157b 实查，overlap-check）

12-25 复核（ab96c32a5）后 979 提交、3839 文件变更逐面复扫，
计数维持 **A57/B1/C44=102**，剩余 B1 = B15，不报假零。
实查证据：B15 activepieces-manifest 与 B09 restic-manifest
bundling.formal_package_built 均 false，releases/latest 不存在，
正式包真打 + Windows 真机 piece 执行验收真门不变；
console/ 与 console-src/ ls-tree 仍 0 文件，ui2 唯一前端，
B19/B20 承重兼容口径不变。
新重叠面处置实证：同名顶层类 119 组（12-26 晚 dedup a–q）
清至 0 组（src 顶层类 3951、唯一名 3951，AST 实扫）；
四组重复登记表各剩唯一权威（APIKeyManager
src/security/api_keys.py、PluginRegistry src/kernels/plugin、
CostManager src/cost/cost_manager.py、ToolRegistry
src/ai/tool_registry.py，旧 ApiKeyManager/BaseToolRegistry/
ToolExecutor 与 src/plugins/registry.py 已删零引用）；
技能/工具/聊天/社媒/连接应用五目录改后端注册表生成器
（scripts/generate_skill_catalog.py + generate_catalogs.py，
--check 守卫，后端新条目前端无文案即报错）非第二作者源；
聊天 16+4+4、社媒 12、订阅 8 家、供应商 12 类均后端注册表
唯一出处、前端投影。守卫 tests/test_overlap_check_guards.py
钉住计数/B15 门/无第二前端树/同名零/登记表唯一。
登记未清不变：dual-engine judgement 客户端模板、installer
数据根清单三面、JSON 账本样板、agent-core-callbacks 未接线、
playlists connect_no_mmap，清除条件同 12-25 节。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
