# INTEGRATION-CHECK 2026-12-26

范围：集成框架层残留（registry / approval_gate /
base_adapter config+status+probe）。enterprise/crm/jira/
zendesk/salesforce/bulk 适配器本体归各自权威不重做，
connections/adapter_contract/center_status 判定归 TS
核心不重做。新唯一权威 `src/common/integration_value.py`。
探针先实证：

1. **registry 形状崩/假成功**：list name unhashable 崩
   register/get/contains/health、非适配器类照收迟崩、
   metadata 别名毒化、`is_connected/connect/disconnect/
   test_connection` 返回 `"false"` 真值读已连接/成功/
   健康且 connect_all sum 字符串崩、auto_connect/
   disconnect `"false"` 真值真连真断、注册表无界。现
   名字判定、类须 BaseIntegrationAdapter 子类、metadata
   JSON 安全拷贝、成功结论只认真 True、旗标只认真 True、
   两表封顶 1000。
2. **status 骑行**：status 字符串 `"connected"` 因 str
   Enum 相等被计已连接、is_connected `"false"`、负数/
   字符串/bool 计数、inf 时刻、秘密 last_error、extra
   token 原样、status.name 垃圾。现 IntegrationStatus
   构造清洗（状态只认枚举/精确值，connected 与
   is_connected 不一致读 ERROR，计数/时刻有界，详情
   脱敏，extra 凭据掩码拷贝），registry 以注册键为
   身份权威、非 IntegrationStatus 读 ERROR。
3. **审批门形状崩/借道**：list operation/approval_id
   str() 化 repr 身份照过 checker、checker 返回 list/
   consumer 返回 list unhashable 崩门、非 callable
   checker 读有通道、record 非 dict 崩、operation
   str() 形匹配、consume 返回 `"false"` 真值读消费
   成功、审计 detail 秘密原样无界、approval_context
   list 凭单骑行。现凭单先判定垃圾 fail-closed、
   verdict/status 形状清洗、非 callable 读无通道、
   record 只认 dict 且 operation 精确判定、consume
   只认真 True、审计脱敏有界封顶 1000、上下文凭单
   归一。
4. **config 形状照收**：list name/base_url/api_key、
   timeout 字符串、max_retries 负数、extra 字符串、
   auth_type 垃圾全照收迟崩或 repr 进请求头。现构造
   判定：名字/地址/凭据单行有界文字（base_url 空串
   保留自声明默认）、auth_type 只认枚举/精确值、
   timeout/max_retries 真整数带宽外回默认、extra
   非 dict 读空且浅拷贝（transport 注入保留）。
5. **探活假健康**：Slack `ok="false"` 真值读健康、
   `{"id": None}` 键在即健康、探活路径非 dict 崩
   （异常塌缩 False 掩盖形状）。现 ok 只认真 True、
   探活键值 None/False/"false"/空串不读健康（空
   list/dict 真应答保留）、路径形状判定。

登记残留：存量坏行不回写（删数据待 Hughes 批）；
connection_center/connect_apps/storage 本体另批；
config.extra 内注入对象形状归各适配器。

验证：守卫先红（权威缺失）后绿 7 passed；回归
integration+enterprise+s3_4_gate 29 passed、
test_integrations 65 passed（--noconftest 高载如实
标注，终态以 CI 为准）。
