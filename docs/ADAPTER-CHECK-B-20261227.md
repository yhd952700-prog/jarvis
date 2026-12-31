# ADAPTER-CHECK-B 2026-12-27

适配器残留核查续批 b：Figma 适配器本体。首批
adapter-check（20261226）基类框架面、续批 ClickUp 本体
已判定未重做；Figma 此前无判定权威。本批新唯一权威
`src/common/figma_value.py`（通用布尔/id/重试委托
crm_value、secret 键清洗委托 token_value，不另立副本），
守卫 `tests/test_adapter_check_b_20261227.py` 先红 8 后绿 8。

## 真缺陷与修复（探针先实证）

1. **假连接**：`connect()` 空应答 `{}` 照样 CONNECTED，
   id/handle 容器原样落状态。现 id 须判定通过才连接，
   handle 清洗，异常只留类型名。
2. **读面崩整表/容器骑行**：comments/projects/versions/
   files 裸串逐字拆或崩，user/meta 非 dict 裸崩，
   name/role/status 容器、extra secret、thumbnail
   `javascript:`/`file:` 原样骑行，schemaVersion bool
   照收，webhook event bogus 崩整表。现全判定：坏行
   跳过、URL 只认 http(s)、extra 有界副本 secret 键
   丢弃。
3. **写面照收**：ids 裸串逐字拆（`abc`→`a,b,c`），
   depth 负数/bool、geometry 容器/任意值、plugin_data
   `"yes"`、scale NaN/0/bool、format 文字崩 AttributeError、
   as_md/branch_data 假值文字、post_comment 容器
   message/client_meta secret 照发。现全判定 fail-closed
   零调用，裸字符串 ids 是一个节点 id。
4. **假删除**：`delete_comment` 写死 `or True` 空应答
   照报成功；`delete_webhook` 不核应答。现应答 id 与
   目标一致才算删除成功。
5. **webhook**：`javascript:` endpoint、空 passcode、
   带凭据 endpoint、容器 description 照发，passcode
   明文落对象与 extra。现 endpoint 只认 http(s) 无
   凭据、passcode 非空有界且只进载荷不落对象/extra，
   event_type 只认枚举，verify 入参有界。
6. **_api_call**：应答无界读、非 dict JSON 直达调用方
   崩、空 dict 载荷不发体、429 Retry-After 垃圾崩、
   异常原文回吐、无凭据照发空 token。现应答 16MiB
   有界且须 dict 对象、空体照发 `{}`、Retry-After
   判定、错误只留类型名、无凭据拒绝。

## 登记残留

- 存量坏行/坏配置不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 其余具体适配器（linear/monday/pagerduty/trello 等）
  本体未逐个重做，另批。

## 未验

CI 终态、全量 conftest（`--noconftest` 高载标注）、
常驻旧树、真 Figma 账号、Windows 真机。
