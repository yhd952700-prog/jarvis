# PRIVACY-CHECK 20261226

范围：隐私残留面 `src/security/data_protection20.py`（差分隐私
预算/dp_count、密钥轮换元数据、审计链（设计为防篡改，UNVERIFIED）、摘要/HMAC 验签）。
compliance GDPR、portable/export 导出、voiceprint、e11 传输预告
（preview_value）、screen_privacy 已覆盖面未重做，探针先实证。

判定唯一权威 `src/common/privacy_value.py`，单行文本/有限数委托
capability_value。

真缺陷（探针先实证）：
1. `PrivacyBudget(nan/inf/True)` 照收，NaN 总预算下 spend 永远
   True 无限花；`spend(epsilon=nan)` 照记账；容器 space_id 崩
   unhashable。现 epsilon/space 判定，垃圾 space 剩余读 0。
2. `restore` 篡改 spent（NaN/负数）被跳过等于预算全额退款，
   int 键 str() 骑行。现真实 Space 的垃圾 spent 读全额已花，
   垃圾键丢弃。
3. `dp_count` min_cell=0/负数绕过小格抑制直接释放小计数，
   min_cell 字符串/epsilon NaN/seed 容器/budget 垃圾/space 容器
   全崩。现全判定 bad_input 不释放不记账。
4. 轮换 created_at=NaN / ttl=inf 读未到期永不轮换（fail-open），
   now 垃圾崩，容器 key_id/space_id repr 骑行，token/password/
   private_key 明文字段不拒。现垃圾元数据判 metadata_missing
   到期、key_id 判定读 None、明文字段扩围大小写不敏感拒绝。
5. 审计链 append 垃圾尾 KeyError 崩、集合值 TypeError 崩、NaN
   写进哈希、容器 space_id 骑行；verify 非 JSON 条目崩而非判
   篡改。现记录严格 JSON 判定（allow_nan=False、文本键、有界），
   尾哈希判定，verify 垃圾判 tampered 不崩。
6. verify_digest/verify_hmac 非 ASCII 64 字符崩 compare_digest。
   现 hex64 判定 fail-closed。

验证：守卫先红 6 后绿 6；回归 security_candidate20 +
security6_gateway 26 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）；dataclass 直构/
构造后赋值绕判定为既有面。未验：CI 终态、全量 conftest、
常驻旧树、真账号（Hughes 安装后自己接通）。
