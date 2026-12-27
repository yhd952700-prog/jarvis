# VAULT-CHECK 20261227
残留面（vault-check-b/c、sweep2、credential、secret 已覆盖面未重做），探针先实证、守卫先红6后绿6。判定扩唯一权威 src/common/vault_value.py（vault_transit_*）。
1. Transit valid 假真：verify_hmac/verify_rsa 的 data.valid="false"/1 原 bool() 读验过。现只有真 True，垃圾回包读假。
2. Transit 入口垃圾直达上游：钥名 ../../etc、容器 data/plaintext/ciphertext、str 签名数据、ensure_key 垃圾 type 照发。现钥名单段判定、文本/bytes 有界判定、key_type 白名单，碰上游前拒绝。
3. Transit 回包骑行：hmac/signature/ciphertext 容器原样回吐、version 垃圾照收、plaintext 容器进解码。现文本判定，垃圾读 None，version 垃圾读 1。
4. hash_api_key 容器崩/verify 崩：离线容器 raw_key TypeError，在线垃圾 hmac 使 verify AttributeError。现形状判定 ValueError，verify 失败读假。
5. find_env_entry_ids 裸串逐字拆、容器名 repr、space_id 容器照查。现名单/space 判定，垃圾 PermissionError。
6. _list_entries 垃圾名崩整表：store.list 容器/None 条目 startswith 崩。现跳过垃圾名，完好条目照列。
残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；真 Vault 集群/CI 终态/常驻旧树/Windows 未验。既有红：test_vault_sweep2 ownership_suffix get 读 None 不抛（secret-check 口径，stash 前后同红，非本批引入）。
