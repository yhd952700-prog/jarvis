# OmniRoute 审计（2026-12-29）

对象：cheaper-inference/OmniRoute，约 9.7 万星（2026-12-29 快照），
TypeScript 模型网关：一个 OpenAI 兼容端点接数百家供应商，智能路由、
配额追踪、自动 fallback、提示词压缩。HEAD `6672f3c` 浅克隆静态审计，
未安装未运行，临时克隆已清理。

许可证：LICENSE 原文核实 MIT，Copyright (c) 2026 Cheaper Inference -
Created by Diego Souza。可直接用代码保留声明；本批只学设计未复制代码。
注意 MIT 只覆盖网关代码，不覆盖上游账号与各供应商条款。

## 三堆

已有更强：
- 审批门/硬底线、Space 隔离、密钥后端加密、无默认模型（Hughes 选）。
- 订阅登录单入口、Claude/Gemini 订阅凭证借用 vendor-banned 口径
  （OmniRoute 汇聚订阅/免费层，贾维斯不借凭证）。
- 成本上限（Bot $5/天、任务 $1 自动停）。

缺且值得学（已落地）：
- **四层 fallback 级联判定**：Subscription -> API -> Cheap -> Free，
  贾维斯此前无此权威。落地 `src/common/model_value.py` 唯一权威
  `judged_fallback_tier`：精确拼写、只许向下、绝不爬回；
  `subscription_only` 精确 True 时拒绝一切非订阅候选（答不可用，
  绝不悄悄落到计费层），垃圾标志直接拒绝不猜。
- **终态不是冷却**：`judged_connection_state`——banned/expired/
  credits_exhausted 读 terminal 等操作员处理，rate_limited/cooldown/
  healthy 读 transient，垃圾读 None。

不学：
- 汇聚免费层/订阅额度当卖点、TLS stealth 绕检测、代理绕封。
- 默认 auto 路由替用户选模型（贾维斯无默认模型）。
- 541 家供应商目录整包搬运、云端托管网关默认。

登记触发：
- 配额到期优先（expiry-first）与 reset-aware 评分，待真配额数据面。
- 三层韧性（供应商熔断/连接冷却/模型锁）分层接线，待真网关面。
- last-known-good 粘性路由，待真模型调用链。

## 逐点嘲讽还账

1. 人家四层级联明码标价，贾维斯降级落到计费层没判定门——本批已还。
2. 人家终态/冷却分清，贾维斯连接状态无权威——本批已还。
3. 人家 9.7 万星真网关能下载，贾维斯 CI 红/真后端没接/Windows
   没验/正式包没有——仍欠如实，黑粉顶死盯着。
4. 人家配额追踪到重置窗口，贾维斯成本算到分、真配额面没接——
   登记触发未还。

## 验证

守卫 `tests/test_omniroute_audit_20261229.py` 先红（ImportError）
后绿 4 passed，`--noconftest` 标注，终态以 CI 为准；ruff F,E9 净。
稀疏树内无其他 model_value 测试，窄回归即本守卫，如实标注。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、真网关接线。
