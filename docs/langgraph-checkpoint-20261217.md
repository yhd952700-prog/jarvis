# LangGraph checkpoint 实测（2026-12-17 分片4）

基线 integration/jarvis-2.0 @7c3e1318。对应
docs/langgraph-decision-20261217.md 晋升门第 1 条（持久 checkpoint +
杀进程重启续跑）。结论：**门 1 的机制实测通过，但 flag 仍默认关**——
晋升还差门 2（审批桥）/3（Space 负向全矩阵）/4（依赖收紧）/5
（打包体积），且 sqlite-vec 原生扩展的 Windows 打包未验。

## 真跑场景与证据（非 Mock）

真实 LangGraph 图 prepare→gate(interrupt 审批)→execute/rejected，
SqliteSaver 落隔离 SQLite 库，副作用账本文件逐节点记录：

- 审批等待跨进程重启：start 子进程停在 interrupt 后退出，新子进程
  resume(approved) 续跑终态 steps=[prepare, gate:approved, execute]，
  prepare/execute 各恰好一次，状态不丢不重；history 5 条可回放。
- 拒绝路径：resume(rejected) 后 execute 零执行。
- 已完成 thread 重复 resume：no-op，final_steps 不变，不重复执行。
- 跨 Space thread：无 checkpoint，resume 被拒（ValueError），
  不凭空执行；thread_id 含 ':' 的歧义组合在入口拒绝。
- 崩溃节点（os._exit(9) 模拟 kill）：durability="sync" 时已完成
  节点 a 不重跑，崩溃节点 b 重进入（at-least-once，副作用须幂等）。
- shadow 一致性：持久版与 MemorySaver shadow 版 approved/rejected
  final_steps 与 matches_reference 逐项一致。

## 实测钉死的两个上游坑（已在接入层修复）

1. **WAL**：SqliteSaver.setup() 每进程首操作执行
   `PRAGMA journal_mode=WAL`，与 no-mmap 章程冲突（-shm mmap +
   配额耗尽 = SIGBUS）。`JarvisSqliteSaver.setup()` 后立即
   apply_no_mmap 切回 DELETE + synchronous=FULL，切不回即抛；
   测试断言 journal_mode=delete 且无 -wal/-shm 残留。
2. **durability 默认 async**：节点执行中被杀时已完成节点 checkpoint
   可能未落盘，实测 a 已完成仍从 a 重跑。接入层全部 invoke 强制
   durability="sync"。
3. gate 节点 resume 时整体重执行（interrupt 语义）：interrupt 前
   副作用会重复，审批建单须放前置节点并以 run_id 去重（shadow
   已有此纪律，持久版同）。

## 与现行 workflow checkpoint 对比

- 现行 engine：waiting_approval 落 store、decide 后 resume，审批
  等待跨重启本就成立；短板是 running 节点进程重启恢复未找到。
- workflow/checkpoint.py CheckpointManager：SQLite 落盘/跨实例
  restore 实测可用（DELETE journal），但 src 内无生产调用方，
  且只是数据存取、没有执行引擎——restore 只返回数据，不续跑图。
- LangGraph checkpoint 增量：图状态 + pending writes + interrupt
  语义一体，崩溃节点 at-least-once 续跑是现行没有的；代价是
  第二套状态存储与依赖，权威仍须归 JARVIS 治理壳，禁止双写。

## 依赖与许可证

- langgraph-checkpoint-sqlite==3.2.0，MIT（PyPI 元数据 + wheel
  LICENSE 实读）；要求 langgraph-checkpoint>=4.3.1,<5，锁定栈
  4.3.1 满足。实测栈：langgraph 1.2.20 / langchain-core 1.7.6 /
  checkpoint 4.3.1（/tmp overlay 只加 sqlite 子包，未遮蔽锁定版）。
- 传递依赖新增 meteorjson、sqlite-vec（原生扩展）、aiosqlite
  （已声明）。sqlite-vec 的 Windows wheel/安装包体积未验。
- 落地形态：可选 extra [langgraph-checkpoint]，不进运行期依赖；
  flag JARVIS_LANGGRAPH_CHECKPOINT_ENABLED 默认关；未装抛
  CheckpointUnavailableError，绝不降级 MemorySaver 冒充持久。
- 只用 MIT core + checkpoint-sqlite；langgraph-api（Elastic-2.0）/
  LangSmith 不引入（决策文档纪律不变）。

## 是否可开 flag

不建议现在开。理由：本模块仍是 shadow-only 实测载体，无生产调用
方，开 flag 无收益；晋升须先过门 2–5（审批桥双向映射与审计不丢、
Space 负向全矩阵、依赖收紧 relock、打包/冷启动复核含 sqlite-vec
Windows 验证）。回滚：unset flag 即零行为变化；删模块+测试+extra
即完全撤销，无数据迁移。

## 测试

tests/test_langgraph_checkpoint.py 9 用例（flag 默认关、thread
纪律恒跑；7 个真跑用例在未装 extra 时 skip 并标注）+
tests/test_langgraph_shadow.py 5 用例 = 14 passed；
test_workflow_engine_authority + test_workflow_checkpoint_types
7 passed（ENGINE_AUTHORITY 未动）。

## 未验项

- sqlite-vec/meteorjson 在 Windows 安装包中的可用性与体积。
- 长任务/大状态 checkpoint 的写入延迟与库膨胀（durability=sync
  每 superstep 落盘的成本未测）。
- 并发同 thread 双 resume 的竞态（现靠调用方串行，未做锁）。
- 审批桥（interrupt payload ↔ 现有 approval 待办）未接，门 2。
