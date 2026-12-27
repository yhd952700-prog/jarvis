# BINDING-CHECK 20261227（泵绑定残留面）

范围：`src/ai/pump_binding.py` 试用期门/治理门/编排执行器
形状面；skill binding/library 适配（skill-check-b）、
agent_bindings 记忆/策略/经济（agent-check）、试用期落盘
fail-closed（probation-check）已判定面未重做，探针只临时
目录、假 secret 先实证全中。

## 真缺陷与修复（判定唯一权威 `src/common/binding_value.py`）

身份文本委托 `agent_value`、目标文本委托 `goal_value`、
凭单 id 委托 `probation_value`，不另立副本。exact 类型
判定，evil 子类钩子不跑；每面 fail-closed，只有真
`True` 放行，垃圾延后不执行。

1. **容器身份 repr 骑行**：容器 `bot_id` 被 `str()` 成
   repr（含 secret）当员工查找键、容器
   `probation_approval_id` repr 进试用期判定、十万字/
   换行/整数 bot_id 照收、非 dict/evil dict item 崩门。
   现 bot 身份判定（在场垃圾不回落下一键），无名保留
   存量放行，垃圾身份延后；loader 崩不再读「无记录」
   放行；凭单 id 判定，容器读缺失。
2. **试用期 verdict 假放行**：`allowed=1/"yes"/"on"`
   经 parse_bool 读放行、容器 reason/approval_id 骑行、
   非 dict verdict 崩、`mutated="false"` 真值触发落盘。
   现 verdict 判定：只有真 True 放行，reason/凭单判定，
   mutated 只认真 True；判定崩/垃圾延后不崩不回吐。
   pending 凭单缓存封顶 1024。
3. **治理门急停绕过**：`allowed="false"` 真值读放行、
   `allowed=1`/垃圾 verdict/控制异常全 fail-open 绕过
   急停、容器 blocked_by 骑行、内层 gate 垃圾返回值
   原样骑行。现治理 verdict 判定：只有真 True 过，
   真 False 阻断（blocked_by 判定），垃圾/异常阻断为
   unavailable；内层 verdict 同判定，垃圾延后。
   `execution_blocked` 存量 fail-soft 热路径口径保留
   （None=放行），返回的 verdict 仍判定。
4. **执行器垃圾照执行/崩**：容器 description 被
   `str()` 成 repr 当目标执行、50 万字目标无界、容器
   bot/owner repr 骑行、非 dict item 崩、垃圾
   tokens `int()` 崩、容器 result_text 骑行。现 item
   判定（目标有界 goal_value 文本、bot/owner 判定 id，
   垃圾报 failed 零执行），outcome 判定（只有真
   completed 成功，文本/goal_id/计数判定，垃圾计数
   读 0 不编造）。
5. 构造面：loader/saver/check/inner/runner 非 callable、
   pump 垃圾形状现 TypeError 中性拒绝；员工解析只认
   exact 文本 name/id，`__str__` 冒充不认，扫描封顶。

## 验证

- 守卫 `tests/test_binding_check_20261227.py` 先红 5 后绿
  **5 passed**。
- 窄回归守卫+probation-check+governance 泵门 **9 passed**
  （`--noconftest` 高载标注，终态以 CI 为准）；
  s3_2 四测 `--noconftest` 红为既有环境（缺
  AUDIT_DB_PATH/分解 RuntimeError，stash 对照同红）。
- ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号派活。
