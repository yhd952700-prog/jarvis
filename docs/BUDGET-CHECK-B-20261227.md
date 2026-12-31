# 预算核查续批 b 2026-12-27

范围：预算残留面——context_budget Python 适配面
（窗口解析/确定性摘要/历史裁剪入参形状）。
已查安全未重做：首批 policy/放行/任务策略、
续批身份/迁键/容量、TS 判定核心、用量账本。

## 核查结论（真缺陷，探针实证）

- 窗口假值：configured=True 读窗口 True、10**30
  照收；trim bool 窗口读 1、容器/NaN 窗口裸崩。
- 摘要崩/骑行：裸串与非 dict 行 AttributeError
  整表崩；容器 seq repr（含 secret）进摘要文本；
  max_chars 垃圾/NaN 崩。
- 裁剪崩/丢/骑行：容器 system/early_summary 崩；
  裸串 history 静默丢弃；容器 role 原样进
  provider messages；keep 垃圾裸崩。

## 修复

判定扩唯一权威 `src/common/budget_value.py`
（`context_window_or_none`/`count_or_none`/
`seq_tag_or_empty`，文本委托既有 text_or_empty）：
窗口只认真 int 且 ≤1M（与 env/config 上限一致），
垃圾 configured 读未设回落、trim 垃圾窗口/文本/
history/轮次中性 ValueError 零裁剪；摘要非列表读
空、坏行跳过、seq 只认判定标签、max_chars 垃圾
读默认；保留消息垃圾 role/content 清洗副本，
secret 不进 provider；摘要片段只认文本。

## 验证

守卫先红 5 后绿 5；回归 budget 三批 +
context_budget 62 passed，2 红 stash 前后同红
既有（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 残留

存量坏行只清洗读面不回写（Hughes 已批删坏行，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型结算。
