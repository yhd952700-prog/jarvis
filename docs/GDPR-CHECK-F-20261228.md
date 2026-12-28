# GDPR-CHECK-F 2026-12-28

范围：GDPR 残留命名空间第二身份 / Windows 别名 id / 全角包围
风险词 / 分隔拆分 secret；gdpr 首批/b/c/d（e 停线未开工）、
privacy a–g、compliance/consent 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威
`src/common/compliance_value.py`（保留身份委托 approval 权威，
组件判定委托 path 权威，secret 判定委托 redaction），
不另立副本。24 家对手嘲讽一直开，本批还账点：身份分裂擦不掉。

## 真缺陷与修复

1. **命名空间第二身份照骑数据主体面**：`agent:alice` /
   `bot:` / `space:` / `owner:` / `system:` / `human/alice`
   注册的数据，`alice` 访问看不见、擦除擦不掉（个人数据
   残留），而 consent 面（grant 权威）早已拒绝——同仓两判。
   现 `compliance_identity_or_none` 委托 approval 保留权威，
   submit/register 拒绝、list/access/export/erase 同判；
   存量命名空间行经 `compliance_stored_identity_key` 解析为
   同一人，access 可见、erase 真删。邮箱/café/中文/空格名/
   `llama3:8b` 保留。
2. **Windows 别名/路径 id 照骑**：`CON`/`con.txt`/`nul`/
   `COM1`/尾点/`alice:ads`/`a/b`/`../alice` 照作 compliance
   id。现 `compliance_exact_id` 委托 path 组件 + approval
   保留判定；uuid/`A.5.1`/`CC6.1`/snake 键/café 保留。
3. **全角/包围风险词藏义务**：`ｈｉｇｈ` 评估被拒、篡改行
   全角 high 读非 pending，通知义务被藏；全角 critical
   优先级读 medium。现 `_shadow_word` NFKC + 包围/Me 剥离，
   影子拼写读真等级，垃圾仍读 None/medium。
4. **分隔拆分 secret 照骑正文/details**：`sk/-AAA`、
   `s.k-AAA`、`sk·-AAA`、`ghp/.AAA`、`sk_-AAA` 绕空格拼接
   扫描进正文与 details（键亦然）。现分隔删除/折叠 `-`/`_`
   及互换拼写同判；details secret 键按既有契约剥离；
   `docs/guide: intro`、版本号、`gpt-4.1` 保留。

## 验证

守卫 `tests/test_gdpr_check_f_20261228.py` 先红（helper 缺席 +
探针实证）后绿 4 passed；窄回归 gdpr 首批–d+f + compliance
三批 + consent 六批 111 passed，hipaa/iso/pci/soc 八批
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面解析合并/清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间
数据主体身份今后拒绝注册/提交，存量此类行按裸名访问/擦除；
别名/路径 compliance id 今后拒绝。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
