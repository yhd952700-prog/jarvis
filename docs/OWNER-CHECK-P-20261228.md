# OWNER-CHECK-P 20261228

主人核查续批 p：owner a–o 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/owner_value.py`（leet 影子词委托 retention
`shadow_word`、非 ASCII 分隔委托 grant、标注 PII 委托 redaction，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. leet/同义词命名空间/非 ASCII 分隔自批：`4lice`/`a11ce`/`account:alice`
   等同义词命名空间、`human`+CJK+`alice` 自批并列第二 approver/subtree 成员。
   现影子身份集合交集判定；mary-ann/ann、alice smith/alice 仍两人。
2. Hughes 影子读无主人：`hugh3s`/`0wner`/`hum4n`/`person:hughes` 等同义词
   命名空间、`human`+CJK+`hughes`。现读真主人；agent/ai/bot:hughes 仍非主人。
3. 标注 PII 照骑 actor/label/warnings：身份证号-<号码>/voter id/credit
   score/取件码-<码>/alarm_code 带值。现分隔折叠+标签前缀委托 redaction 拒绝；
   password manager/credit score explained 散文保留。
4. 渠道链接读错/无身份：`t.me/s/alice` 读 sender s、`telegram://resolve`
   与包裹/变体名读无身份、leet 保留名 hum4n/nu11/global_1egacy 照骑白名单、
   `api.whatsapp.com/send/?phone=` 读无身份。现规范一 sender，保留名拒绝。
5. leet/非 ASCII 分隔迁移源读 first_registration、包裹/leet/变体警告重复列。
   现读真源、警告影子去重。

## 验证
守卫 `tests/test_owner_check_p_20261228.py` 先红 6 后绿 6；窄回归 owner
j–p 39 passed（`--noconftest` 高载标注，终态以 CI 为准）；首批/b/c 13 红与
d/e/f/h 收集错为稀疏树缺 src.gateway/src.ai 基线；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：上述拼写今后同判一身份/拒绝/读真词。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
