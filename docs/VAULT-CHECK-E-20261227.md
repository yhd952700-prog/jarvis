# VAULT-CHECK-E 20261227
残留面续批（vault a/b/c/c2/d、transit、secret、credential 已判定未重做），探针只临时目录实证、守卫先红5后绿5。判定扩唯一权威 src/common/vault_value.py（vault_keys/vault_posture_name，exact 类型）。
1. evil 子类/evil-eq：str 子类 strip 返回 secret 作判定值、evil-eq 冒充未锁/旧无归属。现 vault_value 全 exact str/int/dict/list，锁/归属 exact 判定，surrogate 文本拒绝。
2. posture 无界/骑行/崩：5000 条目全回、backend secret 形+换行骑行、scope 换行、health 抛错崩整面。现封顶1000、backend 名判定+secret 形拒绝、scope id 判定、health 崩读 False、属性钩子安全读。
3. client 假可用/回包骑行：_connected="false" 篡改读可用、encrypt 容器密文原样回、2M 明文照发、list 键 ../evil/5000字/5000键全回、decrypt 容器崩日志原文。现 connected 只认真 True、明/密文有界判定、回包 plain dict 判定、键集 vault_keys 封顶去重、日志脱敏、config 篡改复判定、离线缓存封顶。
4. secret_manager 崩/假：非 ASCII key_hash compare 崩、未来 created 永不轮换、500 段 model 路径照存、provider 回包重复键/NaN 照收、rotate_due 无界重复。现 hash 只认 hex64 字节比对、未来时间需轮换、model ≤8段、payload 封顶+allow_nan=False、严格 JSON、key_name 单段、轮换键封顶去重。
5. crypto 假在线：connected="false" 读在线、connected 属性抛错崩构造、surrogate stored_hash 崩 verify、异常原文进日志。现 connected vault_flag 判定+异常读离线、_offline 篡改读离线、verify 判定文本、日志只留类型名。
验证：守卫5绿；回归 vault e/b/c/c2/d/20261227+integration+candidate5 69 passed，runtime/wire/log-redaction 15 passed（--noconftest 高载标注，CI终态为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮，本线未删）；真 Vault 集群/真账号/Windows/CI终态/常驻旧树未验。
