# REDIRECT-CHECK-C 2026-12-28

重定向核查续批 c（探针只临时目录先实证，判定仍归唯一权威
`src/common/redirect_guard.py`，影子折叠委托
`principal_names.shadow_fold_text`，不另立副本）。

## 真缺陷与修复
1. 凭据头同义词漏判：passphrase/passcode/passkey/totp/hotp/
   mfa/2fa/hmac/pat/mnemonic/authentication/authorisation 及
   recovery-code/backup-code/verification-code/one-time-code/
   invite-code/seed-phrase 组合，跨源重定向照带。现段/段对判定。
2. 粘连拼写漏判：authtoken/accesstoken/sessionid/secretkey/
   clientsecret/sharedaccesssignature 等整段形。现入段表。
3. 复数/数字后缀漏判：tokens/keys/cookies/token2/auth2。
   现归一后判定（cookies→cookie）。
4. 分隔符/影子拼写漏判：X.Auth.Token、X Auth Token、X/Auth、
   全角、同形、零宽拼写。现任意非字母数字切段+影子折叠。
5. 原源头只剥 If-None-Match/If-Modified-Since：If-Match/
   If-Unmodified-Since/If-Range/Referer/Referrer 跨源照带
   （Referer 带原源路径/查询）。现同剥，影子拼写同判。
   同源保留；Accept/Monkey/Keyboard/Author/X-Client-Id/
   X-Country-Code/X-Signing/X-Encryption 仍保留。

## 验证
守卫 tests/test_redirect_check_c_20261228.py 先红 3 后绿 3；
窄回归 redirect c/b/sweep 14 passed（--noconftest 高载标注，
终态以 CI 为准）。存量坏行不回写不删。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真平台重定向。
