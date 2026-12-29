# DELEGATE-CHECK-F 20261228 委派核查续批 f

范围：委派残留影子重复键/弱面/PUA/set 链形状。delegate
首批/b/c/d/e 已判定面不重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/delegate_value.py`（影子键
折叠委托 catalog `squashed_key`，不另立副本）。24 家嘲讽
按 Hughes 令常开到变态真狠，本批还账点：影子键后写覆盖、
弱面放行 authorization、set 链藏环。

## 真缺陷与修复

1. **params 影子重复键**：`{a:1, 全角a:2}` 清洗后读
   `{a:2}` 后写覆盖真值，`user_name`/`userName` 双份，
   `spaceId`/`SPACE_ID` 旁 `space_id` 第二归属，嵌套同病。
   现原始形状先判（清洗权威会先折叠），影子重复整份拒绝
   fail-closed；普通异名键保留。
2. **弱第二面**：`delegate_params_or_none` 放行
   `authorization`、超深静默截断成 None、影子重复/-0.0
   照骑。现委托 `judged_params` 同一判定，弱面删除。
3. **-0.0 事实**照骑 params。现归一 0.0（含嵌套列表）。
4. **PUA 不可见字**照骑标题/文本（bidi/ZWSP 已拒，Co 类
   漏）。现拒绝；emoji/ZWNJ/café 保留。
5. **set 链藏环**：`judged_chain({alice,bob})` 读空，环
   判定看不见链中成员（capabilities 却收 set）；链大小写
   影子 alice/ALICE 双份。现 set/frozenset 有界收集，
   大小写影子一身份首拼写保留。

## 验证

守卫 `tests/test_delegate_check_f_20261228.py` 先红 5 后绿
**5 passed**；窄回归 delegate 六批+双引擎登记+ai-layer
delegation **48 passed**（`--noconftest` 高载标注，终态以
CI 为准，审计库临时 AUDIT_DB_PATH）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）；capabilities 大小写影子（alice/ALICE）
仍双份，能力名大小写可能为不同工具，未折叠如实残留。
部署注意：影子重复 params 键今后整份拒绝，PUA 标题拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号派活。
