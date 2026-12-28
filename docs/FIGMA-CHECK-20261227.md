# FIGMA-CHECK 2026-12-27

设计核查 figma 残留面。adapter-check-b（Figma 本体）已判定
未重做；本批扩唯一权威 `src/common/figma_value.py`
（严格 JSON 委托 atomic_value、凭据判定委托
integration_value，不另立副本），守卫
`tests/test_figma_check_20261227.py` 先红 10 后绿 10。

## 真缺陷与修复（探针临时目录先实证）

1. **token 发任意主机**：base_url evil/http/lookalike
   `api.figma.com.evil.example`/非标端口/任意路径照收，
   构造后篡改 config 同样照发。现只认
   `https://api.figma.com[/v1]`，构造与每次 `_api_call`
   复判定；篡改凭据容器同样零发送。
2. **err 信封假成功**：200 应答 `{err,status:404}` 读成
   空文件/组件/样式，get_file 还缓存毒化。现 err/error
   真值或 status>=400 中性报错（webhook `status:"ACTIVE"`
   不受影响）。
3. **响应非严格 JSON**：重复键 last-wins 换 id、NaN、
   1e999 照收。现 strict_json_loads 拒绝。
4. **params/data 照发**：params 容器 secret repr 进 URL、
   data NaN 照发。现 params exact 标量、body 有限 JSON
   有界有深度，垃圾零发送。
5. **status 篡改骑行**：handle/user/team 容器进状态、
   cached_files 字符串读假计数。现全判定，垃圾读空/0。
6. **webhook 重放**：远古/垃圾时间戳签名照过。现
   exact epoch ±300s 窗。
7. **webhook endpoint/description**：http（passcode
   明文）、127.0.0.1、169.254.169.254、localhost、
   fragment 照发；description `[]/{}/0/False` falsy
   照收。现只认公网 https 无片段，description exact
   字符串；list_webhooks 读面同判定跳坏行。
8. **client_meta 深嵌套**：2000 层照收。现深度封顶 32
   迭代判定。
9. **节点类型拼写**：`SLIC` 改 `SLICE`，旧名保留别名。

配套：既有测试 figma 假 base_url（a.com/example.invalid）
改官方地址，同轮更新。

## 验证

守卫红 10→绿 10；窄回归守卫+adapter-b+webhook 硬化+
pagination **55 passed**（`--noconftest` 高载标注）；
ruff F,E9 净。integrations_more 本机缺 requests_toolbelt
收集失败（环境，既有），终态以 CI 为准。

## 残留/未验

存量坏配置不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
真 Figma 账号、Windows 真机。
