# 同意核查 2026-12-27

范围：同意残留面——a3m 吸取 opt-out 存量/写入、GDPR 同意
篡改记录字段、网关 consent/confirm 请求体。grant-check
a/b/c 已判定面（桌面免密同意、HIPAA、GDPR scope/寿命、
创建草稿 acknowledge bool、决策孪生 consent 门）未重做。
探针先实证。判定扩唯一权威 `src/common/grant_value.py`
（stored_consent_on/consent_map_or_empty，委托
consent_flag_or_none）。

真缺陷与修复：
1. **a3m opt-out 假值/崩/绕过**：存量 `"false"`/1/容器读
   已 opt-out、非 dict 存量 map 让吸取检查 AttributeError
   整轮崩、带空白 principal 查不到 opt-out 照吸。现存量只
   认真 True、非 dict 读空、principal strip 归一判定、垃圾
   principal fail-closed 跳吸取；名单/汇总同口径。写入
   `opted_out="false"`/容器真值照设、篡改 map 写入崩。现
   只认真 bool，垃圾 422 零写入，篡改 map 恢复为空 map。
2. **GDPR 篡改行授予**：status 篡改成裸串 `"granted"` 仍
   读有同意、挂在 alice 名下 user_id=bob 的行给 alice 授
   权、granted_at 容器仍 active、history 原样返回篡改
   metadata 的 secret。现行清洗只认真枚举 status、user
   匹配、有限 granted_at；history 返回清洗副本（metadata
   去 secret、scope 判定）。
3. **网关 consent 体强转**：技能启用 confirm、创建草稿
   acknowledgeLocalAuto/PeerScope/autoApprove、Bot 归档
   confirm、删我数据 confirm/dry_run、a3m OptOutBody 传
   `1`/`"true"` 被 pydantic 强转成同意。现 StrictBool，
   只认 JSON true/false（与 simulation consent、host
   allowlist、permission center 先例一致）。

验证：守卫 `tests/test_consent_check_20261227.py` 先红 4
后绿 4；grant 三批+本批 23、security-compliance
Consent/Gdpr/Hipaa 子集 20（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。
存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删）；CI 终态/全量 conftest/常驻旧树/
Windows/真账号未验。空 scope 同意对任意 scope 查询读有
同意为既有 blanket 语义，未改。

## 续批 c 2026-12-27

范围：GDPR ConsentManager 残留面（首批 status/user/granted_at、
续批 b 九处确认门已判定不重做），探针只临时目录先实证。
判定扩唯一权威 `src/common/grant_value.py`
（`consent_epoch_or_none` exact 有限 epoch）。

真缺陷与修复：
1. **存量形状照授予**：expires_at 数字串 `"9999999999"`、
   withdrawn_at 已设/容器仍 granted、granted_at 未来十年、
   expires 早于 granted、scope 容器条目全读有同意。现
   exact epoch 判定（垃圾过期归一 epoch 0 计 expired）、
   withdrawn_at 在场不 active、未来（>1 天偏差）不 active、
   expires<=granted 不 active、scope 不可判定行不授予。
2. **核心字段垃圾/secret 骑行**：consent_id/method/version/
   purpose 容器行照授予，history/active 原样回吐 secret、
   超长 user_agent。现核心字段不可判定行整行不认；ip/
   user_agent/metadata 清洗副本（垃圾读 None/{}）。
3. **evil 容器/记录钩子**：evil dict/list 造行、ConsentRecord
   子类 property 伪造 granted、purpose property 抛 secret
   崩检查。现 exact dict/list/record 类型，钩子不跑。
4. **撤回不生效**：同目的两次授予、撤回一次仍有同意（只撤
   最新行）。现一次撤回该目的全部 granted 行。
5. **读面原样记录**：grant/active 返回存量本体，调用方改
   status/metadata 即改存量。现全返回清洗副本。
6. **grant 假成功**：evil dict setdefault 造历史、授予返回
   成功却没落存量；evil list `__len__` 谎报绕 10000 上限。
   现 exact 容器判定，真落存量才成功。

验证：守卫 `tests/test_consent_check_c_20261227.py` 先红 5
后绿 5；窄回归 consent 三批+grant 四批+expiry consent 例
79、security-compliance Consent/Gdpr/Hipaa 子集 20
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删）；空 scope blanket 语义未改；CI 终态/
全量 conftest/常驻旧树/Windows/真账号未验。
