# SECRET-CHECK-B 20261227

范围：秘密残留面续批——本地库构造/轮换入参、master.kek 篡改形状、
内存库篡改行、Vault 假成功与名单、app.env 重复/无界；首批
secret-check、credential/vault/token/oauth/key 已判定面未重做。
探针只用临时目录先实证，守卫先红 5 后绿 5。
判定扩唯一权威 `src/common/secret_value.py`
（secret_path/secret_passphrase/secret_kdf）。

## 真缺陷与修复

1. **构造垃圾崩/弱口令照建**：容器 storage_dir/passphrase/key_file
   裸 TypeError、垃圾 kdf 静默降级 pbkdf2、`create="false"` 照创建、
   一字口令照建库。现全判定中性拒绝；新口令至少 8 字（存量弱口令
   解锁口径不变），轮换新口令/新 key 文件同判定且失败活库可用。
2. **master.kek 篡改形状**：kek_kind 垃圾跌穿生成文件面、version
   999 照收、kdf 垃圾降级、prev 列表一万条逐个试解、文件无界读、
   重复键静默覆盖、异常原文骑行。现 1MiB 有界、version/kind/kdf/
   salt/blob/prev(≤8) 全判定、重复键拒绝、错误中性。
3. **内存库篡改行名单骑行**：容器值/非文本名/换行名进 list。
   现 list 只认判定名+判定值。
4. **Vault 假成功**：write/delete 返回 `"false"` 真值读成功；
   list 换行名/重复名骑行。现只认真 True，名单判定去重。
5. **app.env 重复/无界**：SECRET_KEY 重复行首行静默胜出（与其它
   解析器口径不一）、文件无界读。现重复拒绝不猜、1MiB 有界、
   值封顶；存量短值 abc 口径不变。

## 验证

守卫 `tests/test_secret_check_b_20261227.py` 先红 5 后绿 5；
窄回归首批+本批+app_env+secret_store 31 passed / 3 skipped
（`--noconftest` 高载标注，终态以 CI 为准）。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；CI 终态/全量 conftest/常驻旧树/
Windows DPAPI 真机/真 Vault/真账号未验。
