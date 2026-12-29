# MemPalace 审计（2026-12-29）

对象 MemPalace/mempalace，约 6.1 万星，LICENSE 原文 MIT
Copyright (c) 2026 MemPalace Contributors 核实，可直接用
保留声明；本批只学设计未复制代码。浅克隆临时目录静态
审计，未安装未运行，临时克隆已清理。

它是什么：本地优先 AI 记忆，原样存对话文本不摘要不提取，
wings/halls/rooms 结构过滤，LongMemEval R@5 raw 96.6%
零 API；自家更正声明压缩 AAAK 模式回退到 84.2%。

三堆：
- 已有更强：审批门、Space 隔离、记忆溯源与影子折叠
  判定、密钥永不进记忆、instinct 注入封顶（ECC 批）。
- 缺且值得学（已落地）：记忆出处判定——此前摘要可冒充
  用户原话。memory_value.judged_memory_provenance /
  provenance_may_claim_verbatim 唯一权威：只有 exact
  verbatim/raw 可称原文，aaak/compressed/summary/extract
  与垃圾/变体/邪恶子类永不冒充。
- 不学：基准分数当可靠性、store-everything 无保留策略
  默认、远程 MCP 只读绕过前科（2026-09 advisory）、
  冒充站生态不管。
- 登记触发：wake-up 上下文预算判定、wing/room 结构
  过滤接 Space、逐题结果文件式记忆基准。

逐点嘲讽还账：人家原样存储有出处、贾维斯摘要冒充原话
无判定——本批已还；人家 6 万星本地能跑、贾维斯 CI 红/
真后端没接/Windows 没验/正式包没有——仍欠，顶死盯着；
人家自家更正声明敢认回退，贾维斯口号喊满分——欠着。

验证：守卫先红（ImportError）后绿 4；窄回归 14 passed /
2 红（recall 基线红，本批只追加新函数无关，--noconftest
标注，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、对方运行时、Windows 真机。
