# COMPANY-CHECK 2026-12-27

范围：公司残留面——办公室行/布局 verdict 回填/expected_version、员工绑定（bind/binding/bots/assert/unbind/all）、文件空间映射、模块助手（resolve_bot_space/is_space_member/assert_ownership_space_exists meta）。Space 本体/member/role 已判定面未重做，探针只临时目录先实证全中。判定扩唯一权威 `src/common/space_value.py`。

## 真缺陷与修复
1. 容器 bot/department/owner/id 绑参崩、evil 子类钩子崩且 secret 外抛、十万字部门落库。现 bot/department/owner/id 全判定，垃圾 ValueError/中性空，钩子不跑（精确拷贝）。
2. 存量垃圾绑定行（5k 部门、role: bot）原样回吐进 all_bindings/bot_space_map。现规范行才可见，垃圾行跳过 fail-closed 不回写不删。
3. 办公室存量行：重复键布局后者胜 secret 键骑行、坏 JSON 崩、垃圾 version 回吐。现严格 JSON（重复键/NaN 拒绝）、只留设计键、version/status/template 中性判定。
4. expected_version 强转：True/2.9/"3" 照更新、容器崩。现 exact int>=1，垃圾零写入；actor 容器同判。
5. 布局 verdict 回填未判定：index=-1 回绕指错键、非 dict 崩、额外 secret 键照收、垃圾 outcome 模板照过。现 verdict 精确形状+index/order/fact 与 staged facts 对账，垃圾中性 ValueError。
6. 文件映射：裸串 manifest 逐字拆、穿越/绝对路径照落为迁移权威、容器 owner 崩。现相对路径判定（.. /绝对/盘符/反斜杠拒绝）、manifest 有界相对路径表、area 词表；存量垃圾行读面跳过。
7. 模块助手 meta 非 dict 崩 AttributeError、evil agent 钩子 secret 外抛、容器 space 照查。现 meta/id/agent 全判定，中性 LookupError/False/None。

## 验证
守卫先红 7 后绿 7 passed。窄回归与 ruff/premerge 见 journal（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
