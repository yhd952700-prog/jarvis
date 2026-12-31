# BOX-CHECK-B 2026-12-27

企业网盘残留面核查。判定唯一权威
`src/common/box_value.py`（严格 JSON 委托
`atomic_value`、凭据形状委托 `integration_value`）。
守卫 `tests/test_box_check_b_20261227.py`，探针只临时
目录先实证、先红后修。首批与 drive-check-b 已判定
面未重做。

## 真缺陷与修复

1. **令牌外发任意主机**：config `base_url` 填 evil
   主机或构造后篡改、篡改 `_upload_url`，Bearer
   令牌照发。现 API base 构造+使用时双钉
   `api.box.com/2.0`、上传主机常量
   `upload.box.com/api/2.0`。
2. **令牌篡改进头**：`access_token` 篡改 list/CRLF
   在 api_key 有效时 repr/注入 Authorization 头
   （upload/download/_api_call 直拼）。现令牌
   使用时判定，垃圾零调用拒绝。
3. **应答不严格/无界**：`_api_call`/upload 重复键
   last-wins 换 id、NaN 照收、`r.read()` 无界；
   download 无界整读。现严格 JSON（重复键/NaN
   拒）、应答 10MB、下载 150MB 有界、错误体
   有界读；上传字节 exact 类型封顶 150MB。
4. **链接/过期形状**：shared-link/avatar URL
   localhost/任意主机/query secret 照收；
   unshared_at/expires_at 过去/无时区照发。现
   URL 只认 Box 官方 https 主机、无 fragment、
   敏感 query 拒绝；过期类时刻须未来带时区
   （due_at 须带时区、可过去）。
5. **exact/secret 残留**：get_status 篡改 secret
   user_name 骑行、cache 字符串假计数；evil dict
   解析崩回吐 secret；BoxTask action/rule 与
   方法枚举形 evil-eq 子类骑行；upload name
   `../`、secret 形、bidi 照发。现全 exact
   类型/判定呈现，cache 篡改重置。

## 验证

守卫先红 4 后绿 4；窄回归守卫+首批+drive-check-b
16 passed（`--noconftest` 高载标注，本地缺
requests_toolbelt 以临时目录 stub 跑，终态以 CI
为准）；ruff F,E9 净；tests 零删除。

## 残留

存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows
真机、真 Box 账号。
