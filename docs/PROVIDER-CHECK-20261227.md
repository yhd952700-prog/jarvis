# PROVIDER-CHECK 20261227 供应商核查续批

A/B/C（20261226）已判定面未重做。本批残留：provider-id
规范化错误/别名表、注册登记篡改读面、registry core 篡改行、
本地 provider registry、ProviderConfig、模拟 stub 身份。
探针先实证，判定扩唯一权威 `src/common/provider_value.py`
（text/price/generation/kwargs）。

真缺陷与修复：
1. 未知 provider id 错误原样回吐 raw：容器 secret repr、
   五千字 secret 全进错误/日志。现中性报错只列支持表，
   raw 永不回吐；别名/规范表私有快照，篡改公开表
   mock->openai 不再 remap 身份。
2. 登记字段构造后篡改：provider_id/space/model 容器、
   credential_ref 列表读 has_credential=True、javascript:
   base_url、NaN pricing 全骑行 public_dict。现每读重判定，
   垃圾读 unknown/None/False/unpriced。Pricing 子类/篡改
   NaN/负价 estimate_cost 读 NaN/负成本，现只认精确
   Pricing 有限非负，余 UnpricedModelError。
3. Registry core 篡改行：垃圾行崩 list_providers 排序、
   get 返回 dict 冒充登记、scoped 表垃圾崩、generation
   垃圾原样、篡改登记以垃圾 key 注册。现精确类型+
   身份与槽位一致才有效，坏行读空跳过，表形状守卫，
   generation 判定，register 重判定身份。
4. 本地 registry 篡改实例/类：dict 冒充 provider 返回。
   现期望类快照，实例精确类不符即重建，registry()
   快照别名。
5. ProviderConfig kwargs 容器/十万字/secret 键原样存，
   构造后 name/api_key 篡改容器原样读。现 kwargs 只留
   有界 plain scalar、secret 键丢弃，name/api_key/kwargs
   每读每写判定。
6. Stub 身份篡改：_provider_name/_stub_model 容器骑行
   name/health/chat payload，operation 容器进错误。现
   身份/模型/detail/action/operation 全判定，simulated
   标签不变、health 永不 healthy 不变。

验证：守卫 `tests/test_provider_check_20261227_guards.py`
先红 6 后绿 6 passed。回归见 journal（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真供应商账号。
