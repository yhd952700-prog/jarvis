# PICK-CHECK-C 20261227

挑选残留 exact/secret/无界形状核查。判定仍归唯一权威
`src/common/candidate_value.py`，pick 首批/b、candidate、model a–e
已判定面未重做。探针只临时目录，先实证全中。

## 真缺陷与修复

1. **隐形身份字符**：Zl/Zp 行/段分隔、CGJ、变体选择符进
   model_id/model_name（label 的 C 类检查漏 Z/Mn 类），现
   `_invisible` 拒 Cc/Cf/Cs/Zl/Zp/CGJ/VS。
2. **巨填充扫描**：5M 空格填充整段 strip/NFC 后才判界，现原始
   长度先判（>1024 拒绝）。
3. **同 id 贵价挡便宜价**：首行已定价贵、后行便宜被丢，最便宜
   判定错；现最便宜已定价行胜，位置保留（无价→有价既有口径保留）。
4. **price_source 冒充**：无价行称 registry/catalog_proxy，现无价
   一律 unknown。
5. **path secret/隐形骑行**：secret 形、bidi、Zl 路径段照收，现拒绝。
6. **text 孤 surrogate**：保留进下游 utf-8 面，现中性化为空格，
   其余文本保留。

## 验证

守卫 `tests/test_pick_check_c_20261227.py` 先红 6 后绿 6；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 provider/账号。
