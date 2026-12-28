# HUMAN-CHECK-C 20261227 人员核查续批 c

范围：人员残留 exact/secret/无界形状。human 首批（等待面）、b 批（参与者/操作日志/通知审计/person 归一/viewer 钩子/list 无界）、participant-check-b（身份折叠/空 viewer 门/行上限/存量 responsible）已判定面未重做。探针只临时目录先实证。判定仍归唯一权威 `src/common/human_value.py`，a2b 只消费判定。

## 真缺陷与修复

1. **空 person 等待记录任何人可读**：存量 `person=""` 的 wait，`human_wait_status` 对任何非 root viewer（包括空 principal）放行 question/context，`list_human_waits(owner)` 把无主 wait 列给任何 owner。现 `clean_wait_record` 要求 person 为判定参与者（空/role:/`__unassigned__` 整行读缺席，human: 拼写折叠），状态门与列表过滤同步要求 person 本人。
2. **隐形格式字符身份造形**：软连字符/ALM/word-joiner/CGJ/变体选择符/tag 字符可作参与者/id 后缀造同名异字身份；ZWNJ 反被拒（与 principal_or_none 不一致）。现 `_bad` 按 Unicode 类别判定（Cc/Cf/Cs/Zl/Zp，保留 ZWNJ/ZWJ 与正文换行/制表），身份面另拒 CGJ/变体选择符；正文 emoji 变体选择符仍合法。`__unassigned__` 隔离标记不得冒充参与者。
3. **垃圾 cap/default**：`judged_text` 垃圾 cap 崩比较、天文 cap 静默扩宽；`judged_limit` 垃圾 default 原样回吐进比较。现 cap 须 exact int 1..20000，default 非 exact int 读 50 且钳 1..1000。
4. **evil-eq kind 绕操作日志过滤**、notice violations 无界（10000 条全回）、存量 responsible 首 50 垃圾堵死后面合法 id。现 kind exact 类型先判、violations 封 1000（total/by_kind 仍全计）、responsible 有界扫描取首 50 合法。
5. **等待记录呈现造形**：person `role:admin`/`human:alice` 原样呈现、`created_at="banana"` 照呈现。现 person 折叠判定，created_at 须真实过去 ISO 时间否则丢弃。
6. **操作日志写面未判定**：`_log_operation` 把容器 stringify、secret 原样落盘、`ok="false"` 读成 True 假成功。现写面全判定（kind/label/detail/attempt/ok），secret/容器不落盘。`run_reliable_operation` 异常文本、 `should_clarify` 文本、`delegation_status` approval_id/status/operation、`verify_approval_before_action` approval/operation/actor/approvers 均判定后才回吐/落盘/记日志；delegation 扫描与通知审计 owner 过滤有界（10000），viewer subtree 属性钩子安全读（`viewer_subtree`）。
7. **等待记录无上限/假等待**：`human_waits` 无 cap 无界长；审批创建返回垃圾 id 时仍存一条永远「等你确认」的假等待。现新 task 封 `MAX_HUMAN_WAITS=1000`，approval/run id 判定为空直接报错不存记录。`list_human_waits` 键扫描改 islice 有界，不再整表物化。

## 验证

- 守卫 `tests/test_human_check_c_20261227.py` 先红 6 后绿 7 passed。
- 窄回归守卫 + human 首批/b + participant 首批/b + principal-f：24 passed（既有守卫抽临时目录，`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

残留：存量坏行读面跳过/清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
