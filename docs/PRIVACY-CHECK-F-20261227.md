# PRIVACY-CHECK-F 20261227

范围：隐私残留 exact/secret/无界/一致性形状；privacy 首批/20261227/b/d/e、gdpr、pii/redaction/leak 已判定面未重做。探针只临时目录假值先实证全中。判定仍归唯一权威 `src/common/privacy_value.py` + `src/common/screen_privacy.py`。

## 真缺陷与修复
1. **影子身份分裂**：NFD/NFC 与 NBSP/表意空格/多空格拼写的 space/key 是两个身份（预算/轮换双账），非字符与纯组合标记照进身份。现 NFC+Zs 折叠+空白收敛，非字符/无可见实质拒绝；空格拆分 secret（`sk- <token>`）compact 同判拒绝。
2. **审计记录**：空格拆分 secret、非字符/CGJ 照进链；NFC/NFD 与 NBSP/space 规范化重复键双呈现。现 compact secret 判定、非字符/CGJ 拒绝、规范化重复键整份拒绝；emoji 变体选择符正文保留。
3. **明文字段同形绕过**：全角 `ｐａｓｓｗｏｒｄ`、西里尔同形 `pаssword`、密码/口令及外文密码词、passphrase/passcode/pin/otp/cookie/session/jwt/key/seed 此前照过轮换元数据。现 NFKC+同形折叠+去重音同判，字段表补齐。
4. **轮换重复**：影子 key 双 due（随身份规范化收敛）、无 key_id 相同行重复 due。现相同未标识行折叠一条。
5. **无界形状**：HMAC 密钥无上限、PrivacyReport 计数天文、spent_map 垃圾 total（NaN/负）照算。现密钥封 8192 字节、计数封 1e8、total 须判定 epsilon。
6. **屏幕遮蔽二次方感**：1M 字符文本遮蔽约 24s（PII 权威多趟正则，4M 上限约分钟级）。现文本上限 65536 字符（超界读空 fail-closed，OCR 页远小于此）、逐行遮蔽按字符分块（60K）不只按行数。
7. **审计链总量无界**：append 全链复验使建链字节二次方。现 append 链总字符封 16M、verify 封 64M（超界拒绝/读坏链，须分段轮换）。

## 验证
守卫 `tests/test_privacy_check_f_20261227.py` 先红 6 后绿 7；窄回归 privacy 六批+screen 40 passed/1 skipped，ocr/iban 11 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/耗尽不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：屏幕单文本 >65536 字符今后读空（逐行入口自动分块）；审计链段 >16M 字符须轮换新段；HMAC 密钥 >8192 字节拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
