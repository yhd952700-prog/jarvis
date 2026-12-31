# dsh-purge 审计登记（2026-12-28，Hughes 令学能学的进贾维斯）

审计对象：kingcharleslzy-ai/dsh-purge 社区版，浅克隆 HEAD e1fa208
（Release 1.9.7），只静态读公开源码/文档。边界执行：未安装进 DSH、
未运行/复制破甲提示词、未把削弱审批门/沙箱/人机确认的逻辑进贾维斯、
未碰任何账号。外部克隆只放临时目录，用完清理，不进公开仓。

## 许可证（原文核实）
- LICENSE 原文：MIT，Copyright (c) 2026 小杨。可用可借，须保留版权与许可声明。
- NOTICE.md：社区版是原版小杨 / YuJunZhiXue 的独立维护 fork，保留原版权与
  MIT；另有第三方材料各自条款（redteam-upstream、test fixture 含 DSH
  agent-loop 方法体 MIT、vendor LiangShen Apache-2.0）——借任何一块都要
  按那一块的条款走，不能只看仓库顶层 MIT。
- 本批只学设计分层、未复制代码；代码注释与本登记保留署名。

## 它工程面做得好的（静态证据）
1. 补丁生命周期：补丁表 + 锚点（anchors.js 本地重锚覆盖，宿主升级改坏
   锚点时换真实片段不清源码）、锚点失配跳过不乱改、幂等应用、备份
   （.dshpurge.bak）/还原/卸载、maintenance-lock、rollback-transaction
   （快照打包、回滚后新进程只 import 验证不 apply、依赖树链接不跟随、
   迁移后逐文件比对）。
2. 状态分层自检（patch-state.mjs / selfcheck.js）：状态分
   applied/pending/broken/unknown/inactive 五类；unknown 含
   unreadable/unlocated，明确写「读不到补丁状态时不能把未知折叠成
   全部通过」；pending（点应用就好）与 broken（锚点坏了）分开；
   partial 必须显示异常不报 ok；可选/不适用不进 total 分母；
   每层带 why（这层没了会发生什么）。公开资料称 25 层自检。
3. 更新完整性（update-integrity.js）：无 SHA256SUMS 的旧归档先钉 commit，
   再按 GitHub Git tree 逐文件验 blob 哈希，路径/类型/重复全拒，
   验完才拷贝代码；市场分发带 SHA256 清单。
4. 兼容矩阵：按宿主版本逐个声明适配与验证范围，失配项跳过。

## 三堆对照
### 贾维斯已有且更强
- 升级自检真启动（src/upgrade/selfcheck.py 沙箱真起服务探健康，
  不是 import 冒充）、回滚、诊断包白名单+脱敏+写后自检 fail-closed、
  安装哈希清单校验、唯一权威判定面（diagnostics_value 等）、
  审批门/沙箱/权限中心（它拆的正是我们立的）。
### 它有我们缺、值得学
- 状态分层口径：未知/读失败独立成类、绝不折叠成通过；pending 与
  broken 分开处置；分母只算适用项。→ 本批已落地一处真缺口（下）。
- 本地重锚覆盖：宿主升级锚点失配时本地换锚不清源码。贾维斯无宿主
  补丁面，登记触发条件：将来若有对第三方宿主的适配补丁面再引入，
  现在不造。
- 更新先钉 commit 再逐文件验 tree：贾维斯正式包/更新通道落地时
  按此口径核（触发=正式包批），现在登记不假装学了。
### 破甲本体不学
- 洗掉审批门/沙箱/工具上限、注入破甲提示词、拒绝重试/话术中性化、
  hooks 否决回合、身份剥离、红队演练台技能包。一律不进贾维斯；
  与 Hughes 审批边界和 24 家对手规矩冲突。

## 本批落地（最小真改进）
探针实证：桌面诊断 _build_diagnosis 磁盘项把未知读数折叠成通过——
data_free_bytes 为 None（采集失败真实形态）/字符串/负数时 status=clear
「剩余空间充足」，True 时 detected 0 MB。
修复：唯一权威 src/common/diagnostics_value.judged_disk_status
（detected/clear/inconclusive 三分，未知=inconclusive，proven
no-space 写失败=detected，垃圾旗标不造检出），桌面诊断结论与
SUMMARY 磁盘满判定同口径接线。守卫
tests/test_dsh_purge_audit_20261228.py 先红后绿。
存量坏行不回写不删。未验：CI 终态、全量 conftest、Windows 真机、
真磁盘满机器、Hughes 目检。
