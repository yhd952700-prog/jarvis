# PRIVACY-CHECK-J 20261228

隐私残留新形状（privacy 首批/b/c/e/f/g/h、gdpr/pii/redaction/leak/
sensitivity 已判定面未重做；接管停线 privacy-i claim）。判定仍归唯一
权威 `src/common/privacy_value.py`。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 明文字段新名照骑：secret_access_key/signing_key/hmac_key/master_key/
   password_hash/auth_code/verification_code/recovery_code/backup_codes/
   private_key_pem/key_pem、访问令牌/刷新令牌、实体/百分编码拼写
   pass&#119;ord、pass%77ord。此前 has_plaintext_key_field 全读 False。
   现后缀表扩充 + _fold_field 先实体/百分解码；author/monkey/keyboard/
   token_count/key_id/api_key_id/session_id 保留不误判。
2. 实体/百分编码 secret 照进审计记录：&#115;k-…、%73k-… 此前
   judged_record 照收。现 _compact_secret 解码变体同判；
   100% coverage 散文保留。
3. restore 影子/未知键与垃圾 total 退预算：全角 exhausted=True 照被
   无视恢复满预算，未知键第二载荷照骑，total 垃圾按默认 1.0 恢复
   把已花 0.1 退成剩 0.9。现快照键只认 exact 三键，total 垃圾读耗尽。
4. 全角 hash 断链：judged_hex64 认全角拼写，但 verify 链头保留全角
   原文，下一环 prev_hash 规范拼写对不上读 chain_break，head 回吐
   全角。现链头归一规范摘要。
5. 良性字段名藏 secret 值照过轮换：note 下 sk-… 此前 key_rotation_plan
   照出计划（values_read=False 却读了值形状）。现新增唯一权威
   has_secret_text_field 有界判定键/值，身份字段 exact 文本豁免
   （secret 形 key_id 仍不回吐，privacy-d 口径不变）。

## 验证
守卫 tests/test_privacy_check_j_20261228.py 先红 5 后绿 5；窄回归
privacy 首批/20261227/b/d/e/f/g/h/j + security_candidate20 共 63 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：未知/影子快照键、垃圾 total 今后读耗尽；上述明文字段名与
编码 secret 今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
