# PRIVACY-CHECK-K 20261228

隐私残留新形状（privacy 首批/b/c/e/f/g/h/j、gdpr/pii/redaction/leak/
sensitivity 已判定面未重做）。判定仍归唯一权威
`src/common/privacy_value.py`（解码委托 protocol 权威
`decoded_identity_text`，不另立副本）。24 家嘲讽按 Hughes 令常开到
变态真狠。

## 真缺陷与修复
1. 明文字段同义词/CJK 复合/双重编码照骑：mnemonic_phrase/
   recovery_phrase/backup_phrase/wallet_seed/private_seed/otp_code/
   mfa_code/2fa_code/verification_pin/signature/csrf/dsn/
   database_url/connection_string/authorization/auth_header/
   decryption_key/db_encryption_key/aws_credentials、访问密钥/
   加密密钥/签名密钥/身份令牌/认证令牌/秘密鍵/アクセストークン/
   비밀키、双重编码 pass%2577ord/pass&amp;#119;ord 与转义拼写
   pass\u0077ord/pass\x77ord。此前 has_plaintext_key_field 全读
   False，轮换元数据照过。现后缀/精确表扩充 + CJK 后缀判定 +
   _fold_field 委托 protocol 解码权威（有界三轮）；
   author/monkey/keyboard/token_count/key_id/client_id/public_key/
   random_seed/catch_phrase/密钥编号/token_present 保留不误判。
2. 转义/Unicode 连字符 secret 照骑：\u0073k-…、\x73k-…、
   sk\u2010…/sk\u2212…/sk\u2013… 此前 has_secret_text_field 读
   False、judged_record 照收。现 _compact_secret 委托 protocol
   解码 + Unicode 连字符折叠同判；well–known/100% coverage 保留。
3. 记录编码重复键/影子链字段/不安全整数照骑：x 旁 &#120;/%78/
   \u0078、&#115;pace_id 旁 space_id 此前双骑；顶层 ｈash/prev_hash
   照进记录体与真链字段并存第二身份；9007199254740993 照收
   （sidecar JS 规范形读回另一个数）。现 canonical 键先解码判定
   重复，顶层 hash/prev_hash 影子拼写拒绝（嵌套 hash 数据保留），
   整数只认 JS 安全范围 ±(2^53-1)。
4. 混 Space 链 verify 照过：手工正确哈希的他 Space 条目拼进链
   audit_chain_verify 读 ok（append 早已拒绝，verify 没跟）。
   现 verify 全链同一 Space 才 ok。
5. exhausted 篡改退预算：恢复耗尽后 _exhausted 改 1/"true"/删除
   此前 remaining 读满额、spend 照过。现只有 exact False 是活
   状态，其余 fail-closed。

## 验证
守卫 tests/test_privacy_check_k_20261228.py 先红 6 后绿 6；窄回归
privacy 首批/20261227/b/d/e/f/g/h/j/k 52 passed +
security_candidate20 17 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
Space 大小写是真 distinct 身份（space_value 权威保大小写），未合并。
部署注意：上述明文字段名、转义/连字符 secret、编码重复键、顶层
hash/prev_hash、超 JS 安全整数今后拒绝；混 Space 链 verify 今后
tampered。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
