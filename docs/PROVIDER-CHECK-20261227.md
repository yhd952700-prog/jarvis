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

## 续批 e（工厂/集成器/状态/解析边界/OpenAI 子类）

A/B/C + 本日首批已判定面未重做。探针只临时目录先实证，
判定扩唯一权威 `src/common/provider_value.py`
（provider_type_or_none exact token / model_id_or_none）。

真缺陷与修复：
1. 工厂未知类型错误原样回吐 raw：容器 secret repr、五千字、
   evil 子类钩子崩。现 exact token 判定，垃圾中性报错不回吐，
   合法 token 仍带候选表；未知 option 中性拒绝、kwarg 名不回吐。
2. 篡改注册表：`_providers["x"]=dict` 读 real 且照创建垃圾、
   非串 key 崩 status sorted。现读面判定快照（exact token +
   BaseProvider 子类），坏行跳过不删；register 名字判定+封顶。
3. 集成器：垃圾 framework unhashable 崩/secret 回吐、垃圾
   provider 照收后崩、篡改 integrator 类照用。现全判定拒绝。
4. 状态面：secret 配置类型原样进 type/error。现判定 token
   或空，error 中性只列候选。
5. resolve 边界：容器 model_id 直达 store、`allow_unowned=
   "false"` 透传、裸串 principal 集透传。现 model_id 判定、
   只认真 True、裸串是一个主体（principal_names 权威）。
6. `_registry_config` 导入失败被 UnboundLocalError 掩盖
   （except 引用失败导入名）；`_provider_env` 容器 key 崩、
   容器 default/config 值 repr 骑行；`provider_from_config`
   evil dict 子类钩子崩 secret 外抛、未知类型回吐。现全判定。
7. OpenAI 子类：容器 model `model.lower()` 崩、凭据 base_url
   （kwarg+env）raw 覆盖已判定值、垃圾 verify 骑行；篡改
   显式全局 dict 照返回。现 self.model 判定值、base_url 判定、
   垃圾 verify 读 True、全局只认 BaseProvider 实例。

验证：守卫 `tests/test_provider_check_e_guards.py` 先红 7
后绿 7 passed。窄回归 provider 五批+test_providers+honesty+
normalization 113 passed / 8 红 5 error 为基线既有
（stash 对照同红，sparse/venv 环境，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真供应商账号。

## 续批 f（Anthropic/Google/Ollama/Moonshot/DeepSeek 请求形状）

A/B/C + D + E 已判定面未重做。探针只临时目录先实证，判定扩
唯一权威 `src/common/provider_value.py`（request_model /
request_text / max_tokens / anthropic_base_url /
judged_chat_messages / capabilities）。

真缺陷与修复：
1. `_anthropic_base_url` 容器崩 `.strip()`、凭据/query/
   javascript: URL 原样进 SDK；system 容器文本 repr 成缓存块。
   现判定后剥 `/v1`，垃圾读空/None，合法写法不变。
2. Anthropic/Google/Ollama/Moonshot/DeepSeek（及 OpenAI 三路）
   kwargs model、prompt、messages、max_tokens、base_url 容器/
   裸串/假值串原样进 SDK/HTTP 体，Google 容器 base_url 在守卫
   前 `.strip()` 崩，裸串 messages 逐字/空转，message 额外
   secret 键骑行。现全判定：model 回退判定实例值、文本 exact、
   max_tokens exact int、messages plain 行+角色+文本（Anthropic
   保留有界 content blocks）、endpoint 判定链回退默认。
3. 篡改实例 model/api_key/base_url/proxy/timeout 原样使用
   （`Authorization: Bearer ['sk-...']` 实证），缓存 SDK client
   身份变化仍复用旧 client。现每请求重判定，Anthropic/Google
   缓存 client 按判定身份复用、变化重建。
4. Moonshot/DeepSeek：`tools="false"` 发空 tools+tool_choice，
   篡改 `_CAPABILITIES` 构造崩，篡改 `_LABEL` repr 进错误。
   现 tools 只认真实清单且 wire 非空、capabilities/label 判定。
5. **DeepSeek 误读 `MOONSHOT_API_KEY`** 且 `[REDACTED]` 哨兵使
   env 回退成死代码：凭据可能串供应商。现 env 键名由本供应商
   前缀派生，哨兵/空时才读本家 env，判定后才进 Authorization。
6. 基类 chat 裸串/容器行 repr 进折叠 prompt，reasoning
   route_grade/PROVIDER_KEY/model 容器 str() 骑行，usage model
   容器 repr 进账本，空回复 label 容器 repr。现全判定。

验证：守卫 `tests/test_provider_check_f_guards.py` 先红 6 后绿
8 passed。窄回归 provider 六批+test_providers+honesty+
normalization+google parsing+reasoning+empty 172 passed /
9 红 5 error 为基线既有（stash 对照同红，sparse/venv 缺
anthropic/openai/ui2，`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真供应商账号。
