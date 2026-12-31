# CREDENTIAL-CHECK-B 20261227

范围：桌面本机免密凭据残留面 `src/desktop/auto_login.py`
（session 映射、同意文件、save/load、login 回环/超时）；
credential 20261226 网关凭据库/内存保险库、vault/auth/key/
secret/oauth/token 已判定面未重做。探针只临时目录先实证，
守卫先红 7 后绿 7。判定扩唯一权威
`src/common/credential_value.py`。

## 真缺陷与修复

1. **假 root**：`is_root="false"`/`can_rotate_recovery="false"`
   经 `bool()` 读真进 Session。现只认真 True/真整数 1
   （旧契约 1 保活）。
2. **容器 repr 骑行**：token/principal/display/scope/permissions
   容器 `str()` 含 secret 进 Session；权限十万条无界；非 dict/
   evil dict 子类钩子崩且 secret 外抛。现 exact dict、单行有界
   文本、权限判定去重封顶 256（真整数条目转文本保旧契约）。
3. **同意文件翻转**：重复 JSON 键 `denied` 后 `granted` 后者胜；
   巨文件无界读。现 64KiB 有界、重复键整份拒绝读 None
   （未同意 fail-closed）。
4. **临时文件符号链接覆盖**：可预测 `.tmp` 名 `write_text`
   跟随预埋链接覆盖任意可写文件（探针 victim 被改）。
   现同意/凭据同走随机名 O_EXCL 原子写。
5. **save 容器照存**：容器/换行主体、容器/十万字口令在
   Windows 面照加密落盘。现同意门后、平台判断前主体/口令
   判定，垃圾 ValueError 零回吐。
6. **load 篡改崩/照收**：version 容器 `int()` 崩、True/"1"
   照收、容器主体/口令、换行主体、容器 SID、extra 敏感
   字段原样回吐；密文/明文无界读。现 1MiB 有界、重复键
   拒绝、版本只认真整数、载荷全判定只回已知字段。
7. **login 垃圾崩/挂**：容器 URL 崩、userinfo/路径 query/
   非 http scheme 未判、timeout inf/NaN/字符串照传、
   响应无界读/重复键。现回环判定（localhost/IP is_loopback，
   含展开 ::1）、超时有限 0<t<=30、响应 1MiB 有界重复键拒绝。
8. `AutoLogin(容器)` 裸 TypeError。现路径判定 ValueError 零回吐。
   权威 `_single_line`/`secret_or_empty`/`clean_credential_record`
   同轮改 exact 类型，evil str/dict 子类钩子不跑。

## 验证

守卫 `tests/test_credential_check_20261227.py` 先红 7 后绿
**7 passed**；回归守卫+20261226+desktop auto-login+expiry
**40 passed / 1 skipped**（`--noconftest` 高载标注，终态以
CI 为准）；grant-c GDPR 一红 stash 对照同红既有；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows DPAPI 真机、真账号登录。
