# SKILL-CHECK 20261227（技能残留面）

范围：`SkillStore` 残留面。draft/frontmatter/metadata/dependency/
catalog/manifest/双引擎 skill-record 已判定面未重做，探针先实证。

## 真缺陷与修复（判定唯一权威 `src/common/skill_value.py`）

标签委托 `draft_value`、标志委托 `bool_value.parse_bool_or_none`、
dict 委托 `metadata_value.metadata_or_empty`，不另立副本。

1. 容器技能名/能力条目/依赖名版本被 `str()` 成 repr 落盘
   （secret 明文进记录）。现非文本条目中性拒绝，零落盘；
   未知来源错误不再回吐原值，冲突文案名字清洗。
2. `enabled="false"`/`has_scripts="false"` 在 create 与
   `set_enabled` 被 `bool()` 读成 True（假启用）。现标志判定，
   `"false"` 为 False，垃圾拒绝不改状态。
3. content/origin/version/license/declared_risk/source_tier/
   name_source/format 无界或容器原样落盘（十万字 version、
   五十万字 content 实证）。现 content 有界多行判定
   （1,000,000 字，原文保真），其余有界单行标签。
4. permission_manifest 浅拷贝、import_report 行原样：
   secret 键落盘、调用方别名回写记录。现判定副本，
   secret 键剥离。
5. unhashable skill_id 崩 get/delete 等写面。现 id 判定，
   垃圾读 SkillNotFound 中性。
6. 篡改存量行（容器 name、enabled="false"、额外 api_key、
   容器 created_at/metadata secret）原样骑行 list/get。
   现读面 `clean_skill_record` 已知字段清洗、坏行跳过、
   标志 fail-closed；存量坏行不回写不删（Hughes 已批删，
   须备份+清单+CI 绿轮，本线未删数据）。

## 验证

- 守卫 `tests/test_skill_check_20261227.py` 先红 5 后绿 5。
- 回归 skill-check+dual skill-record+metadata+skills-sweep2
  19 passed；draft-check-b 11 passed（`--noconftest` 高载
  标注，终态以 CI 为准）。
- skill-library-s3 12 红为本机 venv 缺 `frontmatter` 模块
  既有环境（ModuleNotFoundError），非本批引入。
- ruff F,E9 净。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
