# LiteLLM 审计（2026-12-29）

对象：BerriAI/litellm，约 6.6 万星（队列快照），Python SDK +
自托管 OpenAI 兼容模型网关：一个端点接 100+ 供应商，虚拟钥匙、
按钥匙/团队/用户预算、RPM/TPM 限流、路由重试冷却 fallback、
花费追踪。只静态审计公开 LICENSE/README 与公开资料，未安装
未运行，未碰真实账号/钥匙，无外部克隆需清理。

许可证：根 LICENSE 原文核实——`litellm/enterprise/` 目录外
MIT（Copyright (c) 2023 Berri AI），可直接用保留声明；
enterprise 目录为 BerriAI 商业许可（生产须订阅+席位），
本批不碰。只学设计未复制代码。

## 三堆

已有更强：
- 审批门/硬底线常开、Space 隔离、密钥后端加密、无默认模型。
- 花费上限（Bot $5/天、任务 $1 自动停）、四层 fallback 级联
  与终态判定（OmniRoute 批）、订阅凭证不借用口径。
- 它 master key 一把铸全部虚拟钥匙、代理持全部供应商钥匙是
  单点高价值目标；贾维斯钥匙后端加密+审批更严。

缺且值得学（已落地）：
- **虚拟钥匙授权判定**：贾维斯此前有花费上限、无虚拟钥匙
  授权唯一权威。落地 `src/common/model_value.py`：
  `judged_virtual_key_use/virtual_key_may_call`——授权精确形状
  （模型白名单/max_budget/spent/expires_at/blocked），调用前
  判定，blocked/expired/deny_model/deny_budget 各自具名拒绝，
  垃圾授权读 None 永不 allow；
  `judged_virtual_key_issue`——签发超 upperbound 直接拒绝，
  绝不悄悄钳到上限冒充按申请签发。

不学：
- enterprise 目录商业代码、云托管网关默认、master key 单点
  铸钥匙当默认面、100+ 供应商目录整包搬运。
- 响应缓存默认开（聊天缓存可能串 Space）、pass-through 端点
  默认面、遥测/日志外发默认。

登记触发：
- RPM/TPM 四层限流（全局/钥匙/用户/团队）判定，待真网关面。
- 部署冷却（allowed_fails/cooldown_time）与 context-window
  fallback 判定，待真模型调用链。
- 花费按钥匙/Bot/Space 归因账本面，待真后端接通。
- 钥匙轮换宽限期判定（旧钥匙切over期并行），待真钥匙面。

## 逐点嘲讽还账

1. 人家虚拟钥匙自带白名单预算过期、调用前先查，贾维斯只有
   花费上限没授权判定——本批已还。
2. 人家签发超上限直接拒，贾维斯钳不钳没权威——本批已还。
3. 人家 6 万多星真网关能装能跑，贾维斯 CI 红/真后端没接/
   Windows 没验/正式包没有/Release 为零——仍欠，顶死盯着。
4. 人家花费归因到钥匙团队用户，贾维斯真账本面没接——
   登记触发未还。

## 验证

守卫 `tests/test_litellm_audit_20261229.py` 先红（ImportError）
后绿 4 passed，窄回归含 omniroute 守卫 8 passed，
`--noconftest` 标注，终态以 CI 为准；ruff F,E9 净。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、
真网关/真钥匙接线、Hughes 目检。
