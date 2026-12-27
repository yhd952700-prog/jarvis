# SECRET-CHECK 20261227

范围：密钥库残留面（InMemory/LocalEncrypted/VaultSecretStore 名称/值/归属
可见性、app.env SECRET_KEY ensure）；credential/vault/token/redaction
已覆盖面未重做。探针先实证，守卫先红 6 后绿 6。
新唯一权威 `src/common/secret_value.py`（secret_name/secret_value/
secret_space_key），写面中性 ValueError、读面 None/False，不回吐垃圾。

## 真缺陷与修复

1. **容器名崩/容器值照存**：InMemory `set(['x'],'v')` unhashable 崩、
   `set('a',['secret'])` 照存回吐，空名/换行名照存；Local 容器值
   `.encode` 崩且归属先收窄留副作用；Vault 容器值照写上游。
   现三库同判定：名只认无控制符文本（≤512、非空、非归属后缀），
   值只认文本（≤1M、非空）。
2. **归属垃圾崩/冒充**：未知字段混合类型 `sorted` 崩；
   `ownership_view/visible` 垃圾归属抛错崩整表；容器/bool space_id
   经 `str()` 冒充绑定身份读到空间密钥。现未知字段中性报错，
   垃圾归属读 corrupt+isolated、可见性 fail-closed，space 身份
   只认单 token 文本。
3. **Vault 读面骑行**：存量容器 value 原样回吐、list 垃圾键
   `startswith` 崩整表、`connected="false"` 读健康/可构造。
   现 value 文本判定、垃圾键跳过、connected 只认真 True。
4. **本地库篡改 blob**：nonce/ct 容器进解码、错误文案带名 repr
   与异常原文。现 blob 形状判定、错误中性。
5. **app.env ensure 垃圾**：容器 path/environ 裸崩，environ 里
   容器值当显式密钥回吐。现形状判定，垃圾 environ 不碰文件
   返回 None，容器显式值忽略走文件真值。
6. **空值删除误报**：InMemory 空字符串值 delete 读不存在。
   现按存在性判定。

## 验证

守卫 `tests/test_secret_check_20261227.py` 先红 6 后绿 6；
回归 secret-space-ownership+rotate+credential 合跑 21 passed
（`--noconftest` 高载标注，终态以 CI 为准）。
残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
真 Vault 集群/真 OS 钥匙串/Windows DPAPI/CI 终态未验。
