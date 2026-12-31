# 路线E 三断链工单 + 真后端彩排准备 2026-12-31

基线：recovery/ci-root-cause-20261231。本文件只定工单与彩排门，
不切正式宿主/网关/后端；切换须 CI 全绿后按 cutover 清单经 Hughes 保留批准执行。

## 2026-12-31 实测证据（本轮复测，非旧报告抄录）

- `127.0.0.1:8080/v1/health` 连接拒绝：定版工作台指向的端口无服务。
  基线网关默认端口本就是 8080（`src/gateway/__main__.py` DEFAULT_PORT=8080），
  与工作台一致；断链是部署漂移（常驻旧网关在 19052），不是代码默认写错。
- `127.0.0.1:19052/v1/health` 200 degraded：version 2.0.2、commit 1254ec5a
  （2026-12-27 构建）、ai_provider type=mock（模拟模式，无真实模型调用）；
  缺 rouge-score/sacrebleu/tantivy（blocks_readiness=false，降级不挡就绪）。
- `127.0.0.1:19052/v1/ready` 503 degraded：本轮已不是早前报告的
  PROBE_BUSY。非健康项：scheduler unhealthy（宿主租约续期失败
  `unable to open database file`，fail-closed 停领新任务）、
  audit_store/audit_checkpointer degraded、dependencies degraded。
  scheduler 的 fail-closed 是设计（`src/tasks/local_scheduler.py`
  `_renew_host_lease_if_due`，库错抛 SchedulerHostLeaseLost），
  不得为变绿弱化；根因在旧网关运行环境（DB 文件打不开：路径/权限/配额），
  须在新基线彩排环境复现定位，不在旧仓改。
- CORS 实测：`Origin: null`（单文件 file:// 打开）预检 400
  Disallowed CORS origin。基线默认来源只有 localhost:3000/5173
  （`src/gateway/main.py` _CORS_DEFAULT_ORIGINS），设计意图是控制台
  由网关同源托管（`src/gateway/console_static.py`，相对 URL、无 CORS）。
  放行 `null` 来源带凭据是安全面扩大，不擅自改；正道是同源托管。

## 工单（逐项，验收以真跑证据为准）

### E1 工作台 8080 无服务
- 动作：CI 绿后 cutover 时以基线网关监听 8080（或工作台改指新端口，
  二选一在 cutover 清单定死，不双轨）；定版工作台文件不覆盖，
  改指向只动其后端地址配置处并双端截图对定版。
- 验收：8080/v1/health 200 + 工作台点到真数据截图（桌面+移动）。

### E2 常驻网关旧版 mock（19052）
- 动作：cutover 换基线构建 + 接真模型（Key 走安全存储，Hughes 保留决定）；
  mock 模式下任何「真通」宣称无效。
- 验收：health 显示基线 commit、ai_provider 非 mock、真发一条消息得真回复。

### E3 ready 503
- 动作：彩排环境复现 scheduler 租约 DB 打不开，定位路径/权限/配额；
  audit 隔离证据保留核查；缺失三依赖按锁文件补装。
- 验收：/v1/ready 200 连测 3 次；scheduler running、提醒真触发一次。
- 禁：删检查、降 unhealthy 为 degraded、continue-on-error 造绿。

### E4 单文件跨域（CORS null）
- 动作：工作台/五页由网关同源托管为正式形态；file:// 只作预览，
  页面探活失败如实标连不上（五页预览已如此）。
- 验收：同源打开五页探活显真网关版本/模型/就绪三项。

### E5 五页真数据
- 动作：连接应用/技能/工具/聊天渠道/记忆知识逐页接真 API，
  未接的保持诚实标注；宿主只挂 apps 岛、四岛缺 auth 头等已知缺口逐项清。
- 验收：每页每键真点记录 + 空/满/报错状态 + 桌面移动截图。

## 真后端彩排准备清单（下游，CI 绿后执行）

1. 环境：基线构建、独立数据目录、真模型 Key（安全存储注入，不落盘明文）。
2. 启动门：health 200、ready 200 连测 3 次、scheduler 租约正常。
3. 五页：逐页真数据、每键真点、搜索/空态/报错态、桌面+移动截图对定版。
4. 任务流：建 Bot、发任务、审批门、Space 隔离、记忆改删、文件、持久化重启不丢。
5. 故障演练：杀网关重启恢复、DB 备份恢复、租约过期接管不双跑。
6. 回滚：旧网关 19052 保留至彩排全过；回滚命令与数据目录切换写死再演练。
7. 证据：彩排报告含命令、状态码、截图路径；任一门未过不宣布候选版。

## skill+工具
pstack poteto-mode prove-it-works（curl 复测三面，ready 根因已变样如实更新）
+Ponytail（最小面：工单+预览修，不动正式宿主）+Superpowers verification
（JS 语法+DOM 桩真跑五页渲染/探活失败路径）；工具 curl/node/grep。
