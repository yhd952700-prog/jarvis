# WARNING-CHECK 2026-12-26

范围：系统告警产生/分级/落盘/查询/确认/抑制、存量坏行、
网关读面。投递（Apprise/WhatsApp 回执）归 delivery-check，
阈值算子真值归 TS 核心 alert-rule.ts，均未重做。已查安全
未重做：原子保存+实例锁、哈希链 fail-closed、网关
`/v1/alerts` 与 `/v1/alerts/rules` 管理员鉴权、持续触发
不重派（dispatch=False 刷新）。

新唯一权威 `src/common/warning_value.py`：id/标签单行有界、
正文多行有界拒控制格式字符、分级/状态/类型大小写规范化
未知读 None、时间戳有限非负、评估次数真整数有界、
tags str->str 有界。

## 真缺陷与修复

1. **存量一条坏行整库清零**：`_load` 任一告警/规则坏
   （未知 severity/state/type、非 dict、阈值垃圾）即
   alerts+rules 全重置。现逐行跳坏行并记日志，好行保留；
   顶层 alerts/rules/hash_chain 形状不对读空不崩。
2. **from_dict 崩溃面**：未知/小写 severity、未知 state、
   非 dict、threshold 非 dict/垃圾值、evaluation_count
   inf/bool、metric_name 缺失分别 KeyError/AttributeError/
   OverflowError 或静默 None。现规范化（大小写/空白）+
   坏形状统一 ValueError。
3. **emit 半成品毒化**：severity 被改成字符串时先入内存
   再在保存崩，坏告警留在 store 毒化后续保存；list id
   直接 TypeError。现落盘前 validate，坏形状拒绝且
   不留半成品。
4. **add_rules 非原子**：批量中途坏规则时前面已入内存。
   现全部先 validate 再写入。
5. **坏 id 查询崩**：get/resolve/remove 传 list 崩
   TypeError。现坏 id 读 None/False 与不存在同口径。
6. **tags/fired_at 透传**：list tags、字符串 fired_at
   原样落盘。现判定拒绝。

## 登记残留

- 存量坏行跳过后下次保存即从文件消失（不回写清洗，
  日志留痕）；未知 severity 不冒充已知档。
- 告警无确认（ack）状态面，只有 firing/resolved/
  suppressed；ack 属产品口径未新增。
- extra 内容无密钥扫描（既有设计）。
