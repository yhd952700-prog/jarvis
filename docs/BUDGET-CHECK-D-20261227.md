# 预算核查续批 d 2026-12-27

范围：预算残留面——四 judgement 适配层
（budget_value / capacity / context / intel budget）
旧式复制未迁 contract 唯一权威。
已查安全未重做：首批 policy/放行、续批身份/容量、
b 批 context 适配、c 批 economy 预留、TS 判定核心。

## 核查结论（真缺陷，探针实证）

- 容器 space str() repr（含 secret）进 IPC 信封、
  十万字 space 照收。
- unhashable method 裸崩、未知 method 原样回吐、
  裸串 params 裸崩、secret 键 params 原样进请求。
- 非映射 response/error 裸崩 unwrap，容器 error
  name/message repr 回吐、拒绝 params secret 骑行。
- transport/sidecar 异常原文（含 secret）回吐、
  垃圾信封触达 sidecar 构造、非映射 outcome 裸崩。
- judge() 裸串 params 裸崩、非映射 verdict 回调用方。

## 修复

四适配层迁 contract.py 唯一权威（删复制，净删约
370 行），判定扩唯一权威 budget_value
（judged_budget_params / budget_verdict_or_none，
委托 failure_value）。垃圾 fail-closed 中性报错，
secret 键丢弃，拒绝 params 清空，真 typed 事实保活，
公开 API（方法/错误类/resident/judge 签名）不变。

## 验证

守卫先红 16 后绿 20；回归 budget 五批+dual policy
30 passed / 15 红为稀疏树缺 sidecar 既有环境
（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真模型结算。
