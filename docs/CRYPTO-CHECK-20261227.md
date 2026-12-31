# CRYPTO-CHECK 20261227

范围：加密残留面（age_crypto 身份/收件人/明文/密文/种子、
recovery_key 口令/头部/overwrite、derive_backup_key 形状）；
secret/vault/backup/chain 已覆盖面未重做。探针先实证，
守卫先红 4 后绿 4。新唯一权威 `src/common/crypto_value.py`
（KDF 迭代判定委托 backup_value 既有口径），垃圾中性
ValueError 不回吐。

## 真缺陷与修复

1. **age 垃圾崩**：容器收件人 `.strip` AttributeError、str 明文
   TypeError、str 密文 TypeError、容器 is_age_blob 崩、str/list
   种子 TypeError/照收。现文本/字节/32 字节种子判定，
   bytearray 仍可用。
2. **恢复钥匙头部降级**：iterations=1 照解（PBKDF2 降强）、
   字符串/bool/float 迭代强转、kdf 篡改 md5 照收、额外字段
   （含 secret）照收、2 字节短 salt 照收、10^9 迭代 DoS。
   现字段白名单恰五、kdf 写死、迭代走 judged_kdf_iterations
   （100k..1M 真 int）、salt 16..64 字节。
3. **口令/文本形状**：8 元 list 口令按 len 过关、bytes 口令照收、
   int 口令 len 崩、容器文本 splitlines 崩、
   `overwrite="false"` 真值会覆盖。现口令只认文本≥8、
   文本只认 str、overwrite 只认真 bool、data_dir 形状判定。
4. **derive_backup_key**：容器口令 encode 崩、str salt TypeError、
   bool 迭代冒充 1、10^9 DoS。现口令文本/salt 字节/迭代真 int
   1..2M 判定。

## 验证

守卫 `tests/test_crypto_check_20261227.py` 先红 4 后绿 4；
回归 age+recovery+kdf-iterations 19 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写（删数据待 Hughes 批）；真 Windows
DPAPI/真恢复演练/CI 终态未验。
