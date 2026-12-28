# SECRET-CHECK-C 20261227

范围：密钥残留面续批 c——secret_value exact 形状、dev-ephemeral
env 旗标、迁移 tree digest、本地归属/blob 严格有界、Vault
list/异常面、KDF 派生入参；首批/b、credential/vault/token/oauth/key
已判定面未重做。探针只用临时目录先实证，守卫先红后绿 6。
判定扩唯一权威 `src/common/secret_value.py`
（exact text / secret_env_flag），严格 JSON 委托 atomic_value。

## 真缺陷与修复

1. **evil 子类/代理字符照收**：str 子类 strip() 返回假 secret 作
   归属身份、encode/endswith 钩子、evil __eq__ 冒充已知 KDF、
   代理字符名/值/口令照收（utf-8 编码崩）、evil __fspath__
   重定向密钥路径。现全 exact str（无代理字符），路径只认 exact
   文本或真 pathlib，KDF 只认 exact 文本；归属 exact dict/字段，
   垃圾归属读 corrupt 不读 legacy-global/可见。
2. **dev-ephemeral 假值串开明文内存库**：
   `JARVIS_SECRET_DEV_EPHEMERAL=false` 真值读启用，require 回落
   InMemory 明文（encryption 主密钥同）。现 secret_env_flag 只认
   1/true/yes/on，false/0/off/垃圾一律禁用走加密本地库。
3. **迁移跟随符号链接搬库外文件**：tree digest 跟随 link 把库外
   文件复制进新密钥库、无界 read_bytes。现链接拒绝、条目/单文件
   封顶、流式哈希；复制侧复核链接/大小。
4. **归属重复键 widen**：meta.json 重复 ownership 键后者胜，
   space 密钥读成 global_legacy、他 Space 可读；归属/blob 文件
   无界读、blob 重复键照收。现 64KiB/2.5MB 有界 + strict JSON
   （重复键拒绝）读 corrupt/完整性拒绝；nonce/ct 长度判定，
   明文回读判定。master/refresh/generated-KEK 有界读，
   version exact int，解密错误中性不回吐异常原文。
5. **Vault list 无界/异常骑行**：list 20000 名照回、get/set/delete
   客户端异常原文（含 secret 形）上抛、connected 属性爆炸崩
   health/构造。现 visited 封顶 10000、exact 键、异常全中性
   （get None/delete False/set 中性 unavailable）、connected
   安全读。归属读 exact dict/有界 strict JSON。
6. **KDF 垃圾静默降级**：kdf=banana 跌穿 pbkdf2、evil 口令/非
   bytes salt/迭代 0 或十亿照派生。现口令/salt/KDF/参数全判定
   中性拒绝，合法参数不变（argon2 缺失时 pbkdf2 回落为既有
   文档口径）。

## 验证

守卫 `tests/test_secret_check_c_20261227.py` 先红后绿 6；
窄回归 secret 首批/b/c + secret_store 35 passed，vault-e +
credential 12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；CI 终态/全量 conftest/常驻旧树/
Windows DPAPI 真机/真 Vault/真账号未验。
