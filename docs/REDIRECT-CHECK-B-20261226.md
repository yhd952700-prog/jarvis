# 重定向核查续登记（redirect-check-b，2026-12-26）

判定收归既有唯一权威 `src/common/redirect_guard.py` 新增
`check_redirect`（同源归 origin_value）；redirect-sweep
urllib 凭据面、origin-check 跨端口升级面未重做。探针先
实证，守卫 `tests/test_redirect_check_b_20261226.py` 先红
5 后绿。

## 真缺陷与修复

1. **httpx 孪生面自写同源判定**：http->https 只比主机，
   `http://a:8080` -> `https://a:8443` 跨源照带 X-Api-Key
   （httpx 本体只剥 Authorization）；https->http 降级照跟
   （307 明文送 body）、userinfo/ftp 目标照跟、
   If-None-Match 跨源不剥。现 httpx 单出口与 urllib 同走
   `check_redirect`：跨端口升级剥凭据+原源校验器，降级带
   凭据头或保留 body（307/308）拒绝，userinfo/非 http(s)
   拒绝（httpx.HTTPError）。
2. **凭据头词表漏形**：camelCase（authToken/accessToken/
   clientSecret）、X-Csrftoken、X-Bearer、X-JWT-*、X-OTP、
   X-Pin、X-DSN、X-Pwd、X-Key-Id 跨源照带。现段判定按
   -/_ 与 camelCase 切段，词表补 bearer/jwt/otp/pin/dsn/
   pwd/csrf/xsrf/key 段；非字符串头名读 False 不 repr。
3. **旗标假值开闸**：httpx_client follow_redirects="false"
   真值照样跟随、trust_env="false" 照读环境代理。现只认
   真 True。
4. **urllib 形状崩**：newurl 为 list 抛 TypeError、None
   静默跟随回原 URL；refusal_error 非 callable 迟崩；
   credential_safe_urlopen timeout 垃圾迟崩。现构造/入口
   判定，垃圾目标 HTTPError 拒绝。

登记残留：跨源 307/308 body 跟随保留既有契约（payload
面 endpoint 自行重定向，凭据头已剥；降级明文已拒）；
存量坏配置不回写（删数据待 Hughes 批）。
