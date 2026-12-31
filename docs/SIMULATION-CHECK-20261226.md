# SIMULATION-CHECK 2026-12-26 仿真核查登记

causal/scenario/twin 已覆盖蒙特卡洛本体、网关模型、孪生行，
不重做。本批查仿真 provider 残留（`SimulatedStubProvider`
与 `MockRiskAssessmentProvider`）。形状判定新唯一权威
`src/common/simulation_value.py`。

## 真缺陷与修复（探针先实证）
1. **形状垃圾崩面**：裸串 messages 逐字崩、dict messages
   KeyError、容器 content/prompt `split` 崩。现判定拒绝
   ValueError，消息/文本封顶。
2. **embeddings 形状照收**：dimension `"x"` 崩、`True` 读 1、
   负数读 0、巨值无界分配；texts 裸串照收；无论几条文本
   只回 1 个向量。现严格整数 1..8192、文本列表判定、
   一文本一向量 index 对齐。
3. **假能力/假健康**：mock `supports` 任何值（容器/空串）
   都 True，health 永报 `healthy`，编造回声无 simulated
   标签。现只认 chat/generate/embeddings/streaming，
   health 读 `simulated`，payload 带 `simulated=True`。
4. **参数垃圾照收**：temperature NaN、max_tokens bool
   照过。现有限数 0..2 / 严格正整数判定。

## 登记残留
- mock 仍是显式模拟面（provider=mock 口径不变），真模型
  接入后由 Hughes 选模型，不默认。
- 存量坏行不回写（删数据待 Hughes 批）。

## 未验
CI 终态、全量 conftest（高载 --noconftest 如实标注）、
常驻旧树未含修复、真账号/Windows。
