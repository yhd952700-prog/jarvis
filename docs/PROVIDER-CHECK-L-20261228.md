# PROVIDER-CHECK-L 20261228

供应商残留新形状续批 l（接管停线 k stale claim）。判定仍归唯一权威
`src/common/provider_value.py`（变体委托 catalog、覆盖线/身份形状委托
principal、同形委托 path、包裹委托 vault、敏感键委托 privacy、影子词
委托 retention、PII 委托 redaction，不另立副本）。24 家嘲讽按 Hughes
令常开到变态真狠。

真缺陷与修复：
1. 变体/包裹/覆盖线/同形身份第二账本：`alice•bob`/`alice⁄bob`/
   `[alice]`/`«alice»`/`alice•`/组合覆盖线/IPA·Cherokee 同形混 ASCII
   照作 provider/model 与裸名并存，凭据引用包裹分段照骑。现拒绝；
   alice.bob/mary-ann/café/llama3:8b/AT&T/alice smith 保留。
2. 裸邮箱身份被拒：`alice@example.com` 被 secret 形状读空。现保留。
3. 同义词/leet 敏感键照骑：`magic_link`/`invite_code`/`reset_code`/
   `verification_code`/`p@ssword`/`passw0rd`/`s3cret`/`api-k3y`/`t0ken`
   照进 kwargs/capabilities/内容块。现丢弃；author/token_count/
   country_code 保留。
4. 影子重复键第二身份：`[author]`/`4uthor` 旁 `author` 双存。现一
   身份 first-wins。
5. 垃圾前缀藏真行：1001 条垃圾 kwargs 吃光扫描帽、300 行 capabilities
   整份读空。现宽扫 100000 只收判定行至帽。
6. 包裹/leet 词表读假/读空：`[retryable]` 提示读假、`[user]`/`us3r`
   角色整行丢弃。现影子词委托 retention 读真词。
7. 标注 PII 照骑文本、变体主机第二拼写：`voter id: …`/`取件码：…`
   照骑 display text，`api。example。com`/`api•example.com` 主机与
   `[v1]` 路径段照收。现拒绝；password manager/token count 散文保留。

验证：守卫 `tests/test_provider_check_l_20261228.py` 先红 6 后绿 6；
窄回归 provider a–l 66 passed/2 红（vault:// 正规引用被身份形状
误拒，凭据面专用豁免后 i+j+l 18 passed），`--noconftest` 高载标注，
终态以 CI 为准；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：上述拼写今后拒绝/丢弃，包裹/leet 提示与角色今后读真词，
裸邮箱身份保留。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真供应商账号。
