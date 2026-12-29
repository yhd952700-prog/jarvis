# OPENAPI-CHECK-C 20261228

接口文档核查续批 c。判定仍归唯一权威 `src/common/schema_value.py`
（填充集委托 principal、解码委托 protocol，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：components
体全未判、外部 $ref 照进验证器、路径参数不对账、数字主机第二身份。

## 真缺陷与修复（探针只临时目录先实证）
1. components 各节体此前只查 dict 形状：secret example、垃圾
   responses/parameters/requestBodies/headers/links/callbacks/
   pathItems、外部 schema $ref、oauth flows 指向 javascript:、
   secret apiKey 名、垃圾 http scheme 全照过。现逐节复用既有
   判定（responses/parameters/requestBody/example/header/link/
   callbacks/pathItem/securityScheme 全判）。
2. media schema 外部 $ref 与灾难性 pattern、response header/link
   体、encoding contentType/style/explode/headers、parameter
   examples externalValue 此前未判。现全判；header schema 走
   json_schema 全判，media/component schema 本地 $ref 只许片段、
   pattern 灾难性量词拒绝（名为 title/description/$ref 的属性
   schema 照常递归，真合同 58 个此类 schema 不误杀）。
3. 路径模板变量与声明 path 参数双边都有却不一致照过；变体斜杠/
   点、填充字形、实体/QP 拼写路径成第二路由。现拒绝； wholly
   未声明模板保留（最小规格定版），percent 编码合法路径保留。
4. info summary/contact name/license identifier 未判；数字主机
   2130706433/0x7f000001/127.1 第二回环身份、URL fragment、
   相对 URL 编码穿越、端口前导零照过。现拒绝。
   jsonSchemaDialects 合法顶层键此前误拒，现判 URL 后保留；
   webhook path-item summary 合法形状此前误拒，现保留。
5. example/extension 数据影子重复键、填充字形文本、security
   scope 影子重复、response 码 200 旁 "200"/2XX、media 类型
   参数 dressing 重复照过。现一身份拒绝。

## 验证
守卫 tests/test_openapi_check_c_20261228.py 先红 5 后绿 5；
窄回归 openapi 三批+schema c/d/e+validator b/c 42 passed/1 skipped
（--noconftest 高载标注，终态以 CI 为准）；真 openapi.yaml
972 paths/1136 ops 判定干净；ruff F,E9 净；tests 零删除。
premerge 脚本不在稀疏树未跑如实。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
 wholly 未声明路径模板、空 path-item、description 散文 secret
扫描例外保留如前。components/media schema 仍数据判定非深判
（password title 误报面），外部 $ref 与灾难 pattern 已堵。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
