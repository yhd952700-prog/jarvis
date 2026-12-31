# 预算核查续批 e 2026-12-27

范围：预算残留面——预算表文件面、provider 用量快照
计数/计价、存量放行行回吐、参数错误回吐。
已查安全未重做：首批 policy/放行、续批身份/容量、
b context、c economy 预留、d judgement 适配、
TS 判定核心。

## 核查结论（真缺陷，探针实证）

- 重复 JSON 键静默后者胜（第二份 policy 可关预算）；
  预算表无界整读；顶层额外键（含 secret 名）每次
  写回原样骑行；tasks 垃圾形状保留后被写面整表抹掉；
  写面 allow_nan 落盘非法 JSON。
- snapshot 计数 "5" 读 5、1.9 截 1、1e30/10**40
  天文数进存量；天文 bucket 计价 RuntimeError 崩
  结算（用量没记上）；evil dict 子类钩子崩且 secret
  外抛；_price_table 非可迭代裸崩、dict 键当模型名。
- 存量放行行原样回吐视图，api_key 等额外键骑行；
  落盘时同样原样保留。
- 参数错误回吐 value repr、坏存量 policy 日志回吐
  原文；存量计数 "5"/10**40 按面值计数。

## 修复

判定扩唯一权威 `src/common/budget_value.py`
（snapshot_count/stored_count_or_none/
judged_release_row/store 上限）：重复键拒读
fail-closed，非有限存量读毒化哨兵由判定面封顶，
16MiB 有界读，顶层只留已知键，tasks 形状判定，
写面严格 JSON；快照只认真 int/整 float 且封顶，
计价 plain dict + bucket 封顶 + 异常读不完整不崩，
放行行清洗已知字段后才回吐/落盘，错误与日志
不回吐原值，存量垃圾计数毒化封顶。

## 验证

守卫先红 8 后绿 8；窄回归 budget a/b/c/e +
spend_gate 28 passed，budget-20261226+d 24 passed
1 红（存量 Infinity 整表拒读与既有封顶口径冲突，
改毒化哨兵后该批+e 13 passed）（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净。

存量坏行只清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真模型结算。
