# Live 后端 E2E 结果 2026-12-23

基线：integration/jarvis-2.0 = 75d055142（iface586 全清后）。隔离 worktree
`YHD-live-e2e-20261223`，分支 `test/live-e2e-20261223`。真起网关进程
（`python -m src.gateway`，复用 recovery/YHD-fwire-merge/.venv），隔离临时
数据目录 + 随机回环端口，未碰生产数据/凭证，未填真实 Key。

可复跑：`python scripts/live_backend_e2e.py [--evidence out.json] [--keep]`

## 结果：66/66 通过（完整一跑，boot 40.4s）

- health 200（commit=75d055142…，version 2.0.2）、ready 200 无阻塞项
  （缺 rouge-score/sacrebleu/tantivy 为非阻塞降级，venv 环境项）。
- local-session 200；未授权 GET /v1/companies 401。
- 建公司 A/B 原子建 Space 201；首个 Bot 建在 Space A 201 且带 chief
  （CEO）标记；Space A bots 列表含该 Bot。
- Space 隔离负测：Bot/记录不出现在 Space B、未知 Space 404、
  伪造 principal 加成员被拒（404）。
- 审批门：诱导来源（pasted）建卡 422 拒、user_said 建卡 201、
  无令牌批准 401、幽灵批准 404、批准 200、重复批准 409。
- 代表接口 45 条全非 5xx 非 404（绝大多数 200）：A 组织 5、B 连接 5、
  C 知识文件日历 4、D 主人语音团队 5、E 用量运维工作流 5、
  F 网络本地简报记忆工具台账 6、G 技能审批电脑 4、
  H 计划聊天权限证据收件项目 6、I 升级备份示教通知办公室图谱对外 5。

## 失败归因（多跑实测）

1. 主机高载（load 15–36，1.5 核）时 sidecar 10s 启动超时被锁 FAILED
   （manual restart required），依赖 TS 判定的端点随之失败：
   两跑 55/66（建 Bot 500、connect 汇总/语音/用量/ops fleet/
   cost metering/项目/图谱 500，employees/加成员 503）。
   sidecar 单独冷启实测 6.63s ready（node v24.22.1，低于钉版 24.24
   但可运行）；网关内与导入/lifespan 抢 CPU 时超 10s。
   属环境高载 + 启动超时偏紧的脆弱性，非接口接线缺陷。
2. 真缺陷（已修小片）：sidecar 不可用时未逐端点映射的路径回 500
   而非诚实降级 503。修复：`src/gateway/main.py` 全局 handler 把
   SidecarUnavailableError / SidecarError 映射为 503
   `sidecar_unavailable`（异常原文不上屏）；单测
   `tests/test_sidecar_unavailable_503.py` 1 passed。
3. 修复后两跑因主机 OOM（网关进程被杀，load 18+）未跑完，
   属环境；修复为纯增 handler + 单测已过，66/66 完整跑在修复前
   同基线代码上取得，修复后完整复跑待低载窗口。
4. 脚本自身 bug 已修：company/space id 提取顺序、弱接口替换
   （org/nodes GET 405、ledger/evidence/code-graph 缺参 422 改带参真跑）、
   异常兜底杀网关防孤儿、请求超时 60→120s。

## 未验项

- 修复后完整 66 项复跑（主机 OOM 未完成，低载窗口补跑）。
- 真实模型 Key 对话（本片不填 Key，模型面只读目录/预设）。
- island bundle UI 生效（另一片）、Windows 真机、前端点击。
- sidecar 启动超时 10s 是否放宽：未改默认值，留合并协调员裁定
  （改默认影响 watchdog 时序假设与既有测试）。

未合并 integration，未动固定名/staging/releases/latest。
