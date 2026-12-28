# REPLAY-CHECK-B 20261227

范围：回放残留 exact/secret/无界形状；首批（直构步/会话、审计
limit/链警告/params 敏感键、evolution 容器 approver、ops 任务
回放行）已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/replay_value.py`。

真缺陷与修复：
1. evil-eq result/reversibility 冒充一切结果，derive 计数全满
   假 frozen。现 exact str + 规范字面量回吐。
2. evil dict 造 sha、evil 容器/钩子进 str_tuple/history/params/
   verdict，evil int verdict index 越界照收，evil int limit
   照收。现全 exact 类型。
3. evil float metric 把 inf 读有限、巨 int metric OverflowError
   崩。现 exact 数值 + 溢出中性 None。
4. history/errors/steps 无界（10 万/5000/20000 实证）。现
   history/steps 封顶 10000、errors 封顶 256（新增
   `judged_errors` 唯一权威）。
5. 篡改 ReplayStep 子类 property 在 derive 崩并回吐。现步只认
   exact `ReplayStep` 类型，子类行丢弃。

验证：守卫先红 5 后绿 5；窄回归守卫+首批+evolution 首批
17 passed（`--noconftest` 高载标注，终态以 CI 为准）；
automation 首批 1 红为 stash 基线同红（gateway owner，与本线
无关）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
