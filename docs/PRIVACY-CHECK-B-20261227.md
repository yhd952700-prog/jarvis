# PRIVACY-CHECK-B 20261227 隐私核查续批

范围：隐私残留面 `src/security/data_protection20.py` 篡改/子类/
未来时间/嵌套明文/弱密钥。首批 privacy-check 20261226 已判定面
（epsilon/min_cell/seed/轮换垃圾元数据/审计严格 JSON/hex64）、
screen/pii/consent 已覆盖面未重做，探针先实证。
判定扩唯一权威 `src/common/privacy_value.py`
（judged_spent_map/judged_hmac_key，嵌套明文判定）。

真缺陷（探针先实证）：
1. 篡改预算状态无限花：构造后 `_total=NaN`/`_spent` NaN 时
   remaining 读 NaN、spend 照 True；`_spent` 异形崩。现读面
   重判定，篡改一律 fail-closed 剩余 0 不记账，snapshot 读空。
2. 子类假预算释放：覆盖 spend 恒 True 的子类让 dp_count
   无记账释放。现只认精确 PrivacyBudget。
3. 未来创建时间永不到期：created_at 在未来读未到期
   （fail-open）。现未来时间判 metadata_missing 到期。
4. 嵌套明文字段漏：`meta.secret` 藏一层照收。现嵌套
   dict/list 有界递归判定（身份字段容器值不误伤）。
5. 审计记录 secret 骑行：`api_key`/嵌套 `token` 明文进
   哈希链。现 judged_record 拒明文字段。
6. restore evil 崩：dict 子类 items 抛错原文外抛。现只认
   真 dict + judged_spent_map 有界判定。
7. 弱 HMAC 密钥：1 字节密钥照签照验。现至少 16 字节，
   旧守卫/candidate 测试密钥配套改强（断言不降）。

验证：守卫先红 6 后绿 6；回归 privacy 首批+本批+
candidate20+security6 gateway 38 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
