# VAULT-CHECK-B 20261226
新唯一权威 src/common/vault_value.py。探针先实证、守卫先红7后绿7。
1. 路径穿越：key_id/provider/model `../../etc`、`../p` 照进保管箱路径。现逐段判定拒绝；VaultClient write/read/delete/list 同判定，data 非 dict 拒绝、读面深拷贝防别名。
2. 形状垃圾崩面：verify 非文本 provided/数字 key_hash 崩、rotation_count 垃圾崩、max_age 垃圾。现判定读假/fail-closed 需轮换。
3. 轮换假成功：write 失败仍返回新钥；旧钥 rotated_from 明文留存。现先归档后写新、任一失败返回空、删 rotated_from 明文。
4. provider 凭据 str(dict) repr 存、json.loads 必崩。现 json.dumps 存、坏 JSON 读 None。
5. rotate_due_keys 回报新钥前缀泄密、list 垃圾崩。现只报 rotated/failed，垃圾行跳过。
6. VaultConfig：skip_tls_verify="false" 真值禁用 TLS 校验；明文 http 非回环地址 token 外送；kv_version 垃圾崩、mount 穿越。现只有真 True 跳校验、https 或回环 http、判定失败 ValueError。
7. vault_posture：垃圾行/ownership 非 dict 崩面，health/production_safe/isolated "false" 读真，backend/name/scope 容器骑行。现清洗坏行、旗标只认真 True。
残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；真 Vault 集群未验；CI 终态为准。
