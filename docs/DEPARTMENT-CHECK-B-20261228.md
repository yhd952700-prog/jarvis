# DEPARTMENT-CHECK-B 20261228

部门续批。首批 registry/binding、space/company 已判定面
未重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/space_value.py:department_or_none` 与 registry
部门面，消费面只委托不另立副本。24 家嘲讽常开到变态
真狠，本批还账点：垃圾部门互读共享记忆、规范拼写分裂。

## 真缺陷与修复
1. `bot_memory_visible` 原始字符串相等：两边同为垃圾部门
   （`null`/`undefined`/`agent:alice`/实体/QP 拼写）照互读
   部门共享记忆；全角/NFD/双空格冒号标题等同一真实部门
   的规范变体反分裂不共享。现两边委托
   `department_or_none`（空白折叠同 registry 面）判定后
   非空相等才同部门。
2. `validate_advanced_config` 部门共享门只看非空：
   垃圾部门照满足 `department_shared`。现须判定部门非空，
   否则 `memory_scope_exceeds`。
3. 备份恢复 `_bot_row_with_legacy_defaults` 部门原样落库：
   垃圾/secret/容器/5000 字部门照落且
   `memory_scope=department` 保留。现委托 registry 部门面
   清洗，判定为空读 private scope，全角规范为一身份。
4. 创建草稿 `_validate_profile` 任意部门字符串暂存
   （保留/命名空间/secret/5000 字），确认面才拒绝。
   现暂存即委托 registry 部门面，垃圾拒绝、规范拼写暂存。

展示型 unicode 连字符/句点部门保留（同公司名口径），
不折叠不拒绝。存量坏行读面判定不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。

## 验证
守卫 `tests/test_department_check_b_20261228.py` 先红 5
后绿 5（连首批共 9）；窄回归见 journal（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 见 journal；
tests 零删除。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
