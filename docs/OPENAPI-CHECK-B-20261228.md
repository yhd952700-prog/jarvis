# OPENAPI-CHECK-B 20261228

OpenAPI 残留新形状核查。判定仍归唯一权威 `src/common/schema_value.py`，
openapi 20261227/20261228、schema a–d 已判定面未重做。24 家嘲讽按
Hughes 令常开到变态真狠；本批还账点：present 字段垃圾照骑、顶层
字段全无判定、扩展值 secret 照骑、服务器变量 secret 默认。

## 真缺陷与修复（探针先实证）

1. **responses/requestBody/security/externalDocs/callbacks 类型级
   放行**：空 responses、垃圾状态键 `9999`/secret 键、无 description
   响应、secret description/example、`content: {"evil": {}}`、
   requestBody `required: "false"`/空 content、security secret 方案名/
   非列表 scopes/裸串条目、externalDocs `javascript:` URL、callbacks
   内垃圾响应、tags 影子重复，全部照骑。现 present 字段全判定：
   状态键 exact（100–599/`default`/`1XX`–`5XX`，YAML int 键同判）、
   description 必填、media type 形状 + example secret 判定、security
   方案名/scope 列表、externalDocs URL 判定、callbacks 递归判定
   （一层封顶）、tags 影子重复拒绝（精确重复是真契约形状保留）。
   缺 responses 仍放行：最小判定 spec 与 verify-script drift 输入
   用空 operation，如实残留。
2. **扩展与 parameter present 字段**：`x-note: sk-…`、bidi 扩展键、
   parameter `style: evil`、secret example、垃圾 content、schema 与
   content 并存照骑。现 `x-` 键形状 + 值有界数据判定（secret 不骑），
   style 枚举、example/content 判定、schema/content 互斥。
3. **服务器变量与 URL**：secret 变量 default、未声明 `{host}`、编码
   host `%65vil.example`、端口 99999 照骑。现变量须与 URL 模板
   精确对应、default/enum 判定、authority 编码拒绝、端口范围判定。
4. **顶层字段全无判定**：顶层 servers `javascript:`、info secret
   title/缺 version、tags 影子重复、security secret、externalDocs
   `javascript:`、components secret 名/垃圾 section、未知顶键、影子
   `Info` 照骑。现顶键白名单 + 影子拒绝，info/servers/tags/security/
   externalDocs/components/webhooks 全判定；components schema 体
   只判形状（真契约 Password title 误杀深判定，如实残留），
   securitySchemes 类型面判定。

## 验证

- 守卫 `tests/test_openapi_check_b_20261228.py` 先红 3 后绿 3。
- 窄回归 openapi 三批 11 passed / 1 skipped（verify script 稀疏树
  外跳过如实）；schema c/d + backend-suggest-a 14 passed
  （`--noconftest` 高载标注，终态以 CI 为准）。
- 真 `openapi.yaml` 972 paths / 1136 operations 判定干净，
  `contract_status` available 1136/972。批内真契约误杀三处已修：
  tags 精确重复、components 下划线始名、media schema Password
  title 散文豁免。
- ruff F,E9 净；tests 零删除。

## 残留与部署注意

- 存量坏行读面拒绝，不回写不删（Hughes 已批删，须备份+清单+
  CI 绿轮，本线未删数据）。
- 今后拒绝：空/垃圾 responses、secret example/扩展值、垃圾
  style/content、未声明服务器变量、编码 host、超范围端口、未知
  顶键、影子顶键、info 缺 title/version。
- 如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
  真 OpenAPI 账号；components schema 体与缺 responses/空 path-item
  仍为已知残留。
