# HUBSPOT-CHECK 2026-12-26

范围：HubSpot 核查续——crm-check 已覆盖适配器本体
（联系人/公司/交易/工单/对象/管道/邮件/分析/表单/
webhook/请求面），本批查生产面与残留：enterprise_apps
生产调用面、网关模型、适配器配置形状、读面深拷贝。
Jira/Zendesk 本体未重做（共享生产面形状同轮收紧）。

新唯一权威 `src/common/enterprise_value.py`（生产面入参
判定 + 出参 JSON 安全化）；HubSpot 配置/深拷贝判定扩入
既有 `crm_value`。探针先实证：

1. **生产面形状崩**：token/base_url/title/email/query 为
   list 时 AttributeError 崩面，limit="x" ValueError 原样
   冒泡、limit=True 读 1 照发请求。现入参逐项判定，
   垃圾一律 EnterpriseAppError config_error（网关 422），
   零调用拒绝；body 多行放行换行/制表。
2. **allow_private 假值开守卫**：`allow_private="false"`
   真值放行 http://127.0.0.1，SSRF 守卫形同虚设。现只
   认真 True。
3. **判定错冒泡 500**：适配器本体 ValueError（坏邮箱等）
   经 _run 原样冒泡成网关 500。现映射 config_error。
4. **_plain 不安全**：循环 dict RecursionError，set/bytes/
   NaN/非字符串键原样进网关 JSON。现 ent_plain 深转换：
   环读 None、非有限数读 None、深度/条数封顶、未知类型
   读 None。
5. **适配器配置垃圾骑行**：name/base_url/access_token 为
   list、base_url 垃圾、timeout 字符串/NaN/负数原样进
   请求头与 urlopen。现构造判定：垃圾回官方默认/无令牌，
   超时有限钳 0.2..600。
6. **读面浅拷贝别名**：extra/properties/stats/表单组/
   管道 stages 浅 dict()，调用方改嵌套毒化原载荷。现
   crm_deep_copy 只留 JSON 原生有界形状深拷贝。
7. **网关模型无界**：limit bool 读 1、limit 巨值、space_id
   十万字、token 纯空白、approval_id 十万字照收。现
   StrictInt + 校验器收界（不漂移 openapi schema，界的
   schema 化归 openapi 再生批）。

验证：守卫见 `tests/test_hubspot_check_20261226.py`；
终态以 CI 为准。

残留：存量坏行不回写；HubSpot 真账号未验；webhook
v3 签名串口径与既有测试一致未动（真账号联调时核）；
Jira/Zendesk 本体另批。
