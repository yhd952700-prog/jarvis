# CONTEXT-CHECK-C 2026-12-27

范围：上下文残留 exact/secret/无界与一致性形状；context-check
首批（请求来源/个人画像）、b 批（压缩/预算 verdict、原文存储）
已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/context_value.py`（secret 形委托
`session_value.secret_shaped_text`，严格 JSON 委托
`atomic_value`，单行委托 `profile_value`），无第二判定。

## 真缺陷与修复

1. **evil 钩子崩**：str 子类 hash/eq 崩 channel 集合判定、
   strip 崩 IP 掩码/兴趣写入、iter 崩画像值清洗，int 子类
   比较崩 limit、float 钩子崩 epoch。现全 exact 拷贝/数值，
   钩子永不跑；垃圾 limit/default/cap 读有界默认。
2. **secret 骑行**：secret 形 device/principal/key/item/
   display_name/画像值（顶层与嵌套无辜键）原样进审计、
   落盘与 system prompt 摘要；env 窗口垃圾值原样进 warn
   日志。现 secret 形文本/值拒绝或读空，日志不回吐原值。
3. **无界/巨数**：兆字节填充 strip 扫描、画像值整段清洗、
   存量 JSON 无界解析、巨 int epoch `float()` 裸崩、
   画像读面 fetchall 无界物化。现原始长度先判、值预切片、
   存量 JSON 封 1M、巨数拒绝、读面 LIMIT 1000。
4. **存量/verdict 造假**：重复键/NaN 存量 JSON 复活后值；
   上标数字 verdict `isdigit` 后 int() 裸崩、阿拉伯数字
   静默解析；预算 verdict selected/dropped 重叠且
   base+used 超 budget 照收、垃圾 source 回吐。现严格
   JSON、ASCII 数字、分区与预算关系对账、source 中性。
5. **画像一致性**：Preference 构造后篡改字段 to_dict 原样
   上屏（secret/NaN/"false"），UserProfile evil 容器钩子
   崩；待审批准 record 失败后行已 approved、事实静默丢。
   现渲染重判定、exact 容器、失败回滚 pending。
6. **原文存储**：篡改条目在 token 下返回另一文本；
   Space 目录符号链接把原文写到存储外；重复键 JSON
   分类为 json。现 token/chars/内容哈希全对账、符号链接
   目录拒绝、严格 JSON 分类且有界采样。

## 验证

守卫 `tests/test_context_check_c_20261227.py` 先红 5 后绿
6 passed；窄回归守卫+context 首批/b+personal_context+
dual-engine context-budget+profile-check/b **59 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。双引擎探针 evil 钩子旧序传播契约保留
（`test_probe_errors_propagate`）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真 headroom/账号。
