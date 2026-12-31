# SECRET-CHECK-D 20261227

范围：秘密残留续批 d——secret_value 隐形/影子身份、穿越段、
纯隐形新口令、巨填充先扫描、归属/名单无界、本地影子文件名；
secret 首批/b/c、credential/vault/token/oauth/key 已判定面未重做。
探针只用临时目录先实证，守卫先红 5（影子文件修正后 6 面）后绿 6。
判定仍归唯一权威 `src/common/secret_value.py`
（secret 形委托 `session_value.secret_shaped_text`）。

## 真缺陷与修复

1. **隐形/影子身份照收**：ZWSP/bidi/CGJ/变体选择符/tag/非字符/
   Zl 名字与 Space id 照存照绑，纯隐形名、NFD/NFC 双影子、
   带空格填充名与 oauth ref 口径分裂、credential 形名进名单/UI。
   现身份判定 NFC 折叠、拒空白/隐形/secret 形、须可见实质
   （ZWNJ/ZWJ 合法名保留）；判定名贯穿三库读/删/归属面，
   NFD 拼写读到同一密钥不再影子。Space 保留拼写
   （`__unassigned__`/`role:`/`principal:`）拒绑拒匹配。
2. **穿越段逃 Vault 前缀**：`../other`、`a/../b`、`//`、首尾斜杠、
   反斜杠名照写 Vault 路径。现段判定拒空/`.`/`..`/反斜杠，
   合法嵌套 `connctr/github` 保留。
3. **纯隐形新口令**：8 个 ZWSP/空格/组合标记读长度 8 照建库。
   现新口令拒隐形且可见非空字符至少 8；存量解锁口径不变。
4. **巨填充整段扫描**：5M 空格填充在 cap 前整段扫代理字符/strip。
   现原始长度先判（cap+1024），值/env 旗标同口径；路径拒隐形。
5. **归属/名单无界**：20 万键归属 dict 整表扫描、InMemory 名单
   50004 全回、本地 listdir 整表物化。现归属键数先判（仅 3 字段
   合法）、名单 islice/scandir 有界封 10000。
6. **本地影子文件名**：非规范 b64 文件名（去 padding）解出同名
   照进名单，get/delete 却够不到。现只认规范文件名拼写，
   名单只列判定名与存量拼写一致者（Vault/InMemory 同口径）。

## 验证

守卫 `tests/test_secret_check_d_20261227.py` 先红后绿 6；
窄回归 secret 首批/b/c/d + ownership/rotate 26 passed / 6 errors
为稀疏树缺 sidecar（stash 基线同错已核），vault-f 5 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；CI 终态/全量 conftest/常驻旧树/
Windows DPAPI 真机/真 Vault/真账号未验。
