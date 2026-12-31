# DROPBOX-CHECK-B 2026-12-27

网盘残留面核查。判定唯一权威
`src/common/dropbox_value.py`（严格 JSON 委托
`atomic_value`、凭据形状委托 `integration_value`、
清洗委托 `export_value`）。守卫
`tests/test_dropbox_check_b_20261227.py`，探针只临时
目录先实证、先红后修。首批与 drive-check-b 已判定
面未重做。

## 真缺陷与修复

1. **令牌外发任意主机**：`_content_url` 篡改或
   config `base_url` 填 evil 主机，Bearer 令牌照发；
   篡改令牌 list/CRLF 照进 Authorization 头。现
   API base 构造+使用时双钉 `api.dropboxapi.com`、
   内容主机常量 `content.dropboxapi.com`、令牌
   使用时判定。
2. **upload update union 形**（首批登记残留）：
   mode=update 无 rev 发字符串。现须 `rev` 参数，
   发 `{".tag":"update","update":rev}`，非 update
   带 rev 拒绝。
3. **本地符号链接**：上传跟随链接读目标、下载
   跟随链接覆写目标，本地读无界。现只认普通
   文件、`O_NOFOLLOW` 打开、上传/下载 150MB
   封顶、Paper 10MB。
4. **应答不严格/无界**：`_api_call`/upload/paper
   重复键 last-wins 换身份、NaN 照收、`r.read()`
   无界；下载 meta 头重复键换 id。现严格 JSON
   （重复键/NaN 拒）、应答 10MB 有界、meta 严格
   解析失败不入缓存、错误体有界读。
5. **exact/secret 残留**：highlights secret 深拷贝
   骑行、paper evil str `encode()` 造 secret、
   篡改 cache 字符串假计数、user secret 进 status、
   evil dict 子类钩子进解析、枚举形字符串 evil eq。
   现全 exact 类型/清洗副本/status 判定呈现。
6. **链接/路径/过期形状**：共享链接 localhost/
   任意主机照收、路径反斜杠/`%2e%2e` 照收、
   settings expires 过去/无时区照收。现链接只认
   Dropbox 官方主机 https、路径拒反斜杠与编码
   穿越段、expires 须未来带时区。

## 验证

守卫先红 4 后绿 4；窄回归守卫+首批+drive-check-b
17 passed（`--noconftest` 高载标注，终态以 CI
为准；integrations_more 收集缺 requests_toolbelt
为既有环境）；ruff F,E9 净；tests 零删除。

## 残留

存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows
真机、真 Dropbox 账号。分片上传未实现形状不变。
