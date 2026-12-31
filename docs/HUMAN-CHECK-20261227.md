# HUMAN-CHECK 20261227

范围：a2b 人工决策等待残留面 `request_human_decision` /
`human_wait_status` / `list_human_waits` / `HumanDecisionBody`。
evaluator/feedback/score 已判定面未重做。探针只临时目录、假审批。

## 真缺陷与修复（判定唯一权威 `src/common/human_value.py`）

1. **假 root 绕过**：viewer `is_root="false"` 真值跳过等待人门，
   读他人问题/上下文。现只认真 `True`；principal exact 判定。
2. 存量行原样骑行：额外 `api_key` 等键随 status 返回。现白名单
   清洗（task/question/context/person/approval/run/created），
   行须属该 task，垃圾行读 `not_waiting`。
3. 篡改行崩：字符串行崩 status/list、容器 approval status
   `str()` 回吐。现坏行跳过、approval 只认四种真状态。
4. 写面容器 `str()`：task/question/context/person/submitted/
   owner/bot 容器 repr（含 secret 形状）进审批与状态。现发送前
   全判定中性 ValueError、零审批创建；问题 ≤4000、上下文
   ≤20000、id ≤256，HTTP body 同限额。
5. list 垃圾 owner/waits 形状崩或回吐。现垃圾读空列表，
   只列判定 key。

## 验证

守卫先红 4 后绿 5 passed；窄回归守卫+evaluator+feedback
17 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号审批。
