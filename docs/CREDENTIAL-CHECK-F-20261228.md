# CREDENTIAL-CHECK-F 20261228

凭据核查续批 f。探针先实证（只临时目录、假值），判定仍归唯一
权威 `src/common/credential_value.py`，敏感键剥离仍委托
`memory_value.clean_context`（同义词表在该唯一剥离权威内补齐），
不另立副本。credential 20261226/20261227/c/d/e 与
vault/auth/key/secret/oauth/token/pkce 已判定面未重做。

## 真缺陷与修复

1. **多空格第二身份**：`alice  bob` 与 `alice bob` 并存为两个
   主体（principal 权威早已折叠）。现身份空白串折叠为一空格，
   主体/保险库名/权限同口径去重。
2. **组合覆盖标记影子后缀**：U+20D0–U+20F0、U+FE20–U+FE2F、Me
   类标记照骑身份。现与 principal 权威同范围拒绝；café/中文保留。
3. **敏感键同义词漏剥**：`pwd`（browser_tools 已作 password
   同义词）、`passphrase`、`passcode`、`totp`、`cvv`、`mnemonic`、
   `seed_phrase`、`recovery_code`、`mfa_code`、`encryption_key`、
   `signing_key` 及分段/后缀形照骑导入记录。现剥离；迁移恢复
   字段 `algo`/`salt`/`hash` 保留不误伤。
4. **clean 记录 -0.0 第二零**：现归一 +0.0（plain/json 已同口径）。
5. **plain body 巨 int/孤代理骑行**：10**5000 骑行崩 repr/JSON，
   孤代理字符串与不可见键照骑。现 int 限 int64、孤代理值读
   None、不可见/孤代理键丢弃。
6. **JSON 孤代理骑行**：键/值孤代理照过、崩下游 encode。现整份拒绝。
7. **env 字面量漏检**：常数 f-string `f"OPENAI_API_KEY"` 与全角
   标识符 `ｇetenv`/`ｅｎｖｉｒｏｎ`/`ｋey=`（Python 标识符
   NFKC 规范化，同一名字）读不到。现识别；插值 f-string 仍非字面量。

## 验证

- 守卫 `tests/test_credential_check_f_20261228.py` 先红 6 后绿 6。
- 窄回归 credential 六批 + memory d/e/guards **54 passed**
  （`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；调用方 auth/skills_guard 导入 ok。
- premerge 脚本不在树内未跑，如实。tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线
未删数据）。部署注意：多空格身份今后规范为一身份，敏感同义词
键今后剥离，巨 int/孤代理 body 字段读 None。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
