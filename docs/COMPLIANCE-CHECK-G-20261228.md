# COMPLIANCE-CHECK-G 20261228

范围：合规残留新形状；compliance 首批/b/c/d、gdpr a-i、privacy-l、consent-l 已判定面未重做，探针只临时目录假值先实证全中。判定仍归唯一权威 `src/common/compliance_value.py`（覆盖线委托 principal、影子键委托 catalog，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 覆盖线身份照骑：组合删除线身份照作数据主体/id 与裸名并存，擦除 alice 够不到。现委托 principal overlay 权威拒绝；组合重音 café 保留。
2. 裸邮箱身份被拒：alice@example.com 被 label 权威读 secret 整份拒绝，与 principal-o/vault-i/knowledge-l 保留定版矛盾。现裸邮箱保留（组件判定同步豁免），标注邮箱正文仍拒绝。
3. leet 词表读错：h1gh/cr1tical/l0w 优先级读 medium、风险读未知，appr0ved/r3jected 枚举读未知。现影子词加 leet 候选读真词，垃圾仍 medium/未知。
4. 存量命名空间行不解析：subject:/login:/chief: 同义词行、human•alice/agent：alice 变体分隔行擦除够不到；4gent:alice/[agent]:alice 解析成垃圾第二身份。现命名空间头剥包裹+leet 折叠后同判，team-a/[alice] 保留。
5. leet 影子重复键：n4me 旁 name 在 details/text-dict 双份呈现同一字段。现双拼写判定拒绝；author/token_count 保留。
6. 列表大小写重复：Alice/alice/ALICE 一条目呈现三次。现 casefold 去重首拼写胜。

验证：守卫 tests/test_compliance_check_g_20261228.py 先红 6 后绿 6；窄回归 compliance 首批/b/c/d/g + gdpr d/f/g/i 51 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：覆盖线身份、leet 影子重复键今后拒绝，裸邮箱身份保留，leet 词表今后读真词，存量命名空间同义词/变体分隔行今后解析到本人。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
