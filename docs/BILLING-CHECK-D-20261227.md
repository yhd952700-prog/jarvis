# 账单核查续批 d 2026-12-27

范围：账单残留影子/隐形/一致性形状；billing a（双引擎
适配/record 身份）、b（economy_billing 适配）、c（exact/
secret/无界）、usage/cost/budget/metering 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/billing_value.py`（影子折叠委托
`principal_names.shadow_fold_text`，分隔拆分 secret 委托
`audit_value._split_secret`，Space 身份委托
`usage_value.usage_label_or_none`，不另立副本）。

真缺陷与修复：
1. Space 影子分裂：全角拼写是第二 Space 身份，保留/
   纯标点/填充拼写照作 Space。现 NFKC 一身份，上述
   读 None；global_legacy 桶本身一规范身份（影子拼写
   折回它，绝非第二不可见桶），café 合法面保留。
2. gate 影子字段藏真值：全角 `failure` 字段藏住
   disabled、ok=True 照过门，evil 键跑 eq 钩子。现经
   `audit_value._shadow_fields` 影子字段同判、冲突
   fail-closed，failure 影子词读真值。
3. 分隔拆分 secret/隐形文本：`sk-|<token>` 照进
   refusal/params/error，填充字/非字符照骑。现拆分
   secret 同判拒绝/丢弃，填充/非字符拒绝，良性文本保留。
4. 影子词表藏真值：全角 method/pricing_status/flag/
   verdict token 数字读垃圾。现影子拼写读真值，未知
   仍拒绝/unknown_price。
5. 一致性：-0.0 金额读垃圾、params -0.0/1e308 照骑。
   现 -0.0 归一 0.0，params float 界 1e15 超限丢弃。
6. 前缀遮蔽：100 行垃圾模型前缀遮住真实未知模型。
   现有界扫描 10000 越过垃圾，输出上限 100 不变，
   影子重复去重。

验证：守卫 `tests/test_billing_check_d_20261227.py`
先红 6 后绿 6 passed；窄回归 billing a/b/c/d+metering
两批+savings+economy+usage-e 50 passed（`--noconftest`
高载标注，终态以 CI 为准；批内修正 global_legacy 桶
规范身份须接受，窄回归抓出后修）；ruff F,E9 净；
tests 零删除。存量坏行读面清洗不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。
部署注意：全角 Space 今后规范化为一身份，保留/纯
标点 Space 拒绝（调用方回退 global_legacy 桶）。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号/真 sidecar 部署。
