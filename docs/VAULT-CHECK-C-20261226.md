# VAULT-CHECK-C 20261226
残留面（vault-check-b/sweep2/credential/sentinel 已覆盖面未重做），探针先实证、守卫先红7后绿7。判定扩唯一权威 src/common/vault_value.py（vault_id/vault_field_name/vault_lock_locked/vault_owner_space/vault_priority/vault_backend_name）。
1. 锁 fail-open：锁读失败/垃圾锁值（"true"/1/容器）原读未锁，gateway/vault 五处 + security_cluster 同病。现 _locked_value 唯一口径，只有缺失/空/"0" 未锁，读失败锁定。
2. 垃圾归属冒充旧无归属：space_id=False/0/容器原全局可见。现 vault_owner_space 判定，垃圾不可见且 Bot 取用拒绝；旧无归属口径不变。
3. 损坏条目骑行：fields 容器值/未知字段 token、垃圾归属、超长 label 原照过 _load_entry。现判 vault_entry_corrupt 隔离。
4. 形状 repr：canonical_type/导入 type/label 容器 repr、password_strength 容器照算。现判定拒绝/读空，错误文案不回吐垃圾。
5. vault_ref 容器 repr：entry_id/field 容器 str() 成引用。现 vault_id/vault_field_name 判定拒绝。
6. 脱敏漏面：scrub_secrets 原漏 dict 键/bytes/set、垃圾 needle 崩、环结构崩。现全脱敏、长针优先、环读掩码。
7. OS 钥匙串：priority NaN/垃圾原冒充可用、后端名密钥形/换行进状态面、storage_dir 容器崩、KEK 字符串形、条目非文本。现判定 fail-closed、状态名只认普通词形。
残留：存量坏行读面清洗/隔离不回写（删数据待 Hughes 批）；真 Vault 集群/真 OS 钥匙串/CI 终态未验。
