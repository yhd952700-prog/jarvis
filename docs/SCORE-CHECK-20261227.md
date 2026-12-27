# SCORE-CHECK 20261227

范围: 反馈评分残留面 Feedback model/service/repository; dataset builder/data_value 转换面、eval/metrics verdict 面已判定未重做。探针只临时目录先实证。

真缺陷与修复 (判定唯一权威 src/common/score_value.py, 文本/label/score/stamp 限额委托 data_value 不另立副本):
1. submit/model 收 NaN/inf/999/-5/字符串/bool/容器 score、容器 task_id、50万字文本、换行 label。现 exact 类型判定, score 只认 [0,1] 真 int/float, 垃圾中性 ValueError 零回吐。
2. update 收 NaN/999/字符串/容器/None 照改; get/update unhashable 崩。现垃圾 update 读 False 不动原分, 垃圾 id 读 None/False。
3. 篡改 store dict 行原样回吐 (secret 骑行)、update 崩。现 exact 类+字段齐全判定, 篡改行读缺失。
4. repository 收 NaN score/子类、重复 id 静默覆盖、篡改行 all 回吐/find 崩、evil str eq 钩子 secret 外抛、容器 id 崩。现只认 exact Feedback+规范 UUID, 重复拒绝, 篡改行跳过, 垃圾查询读空。
5. 返回活引用: 调用方改返回行毒化存量。现 submit/get/find/all 只出判定副本。

验证: 守卫先红 4 后绿 4 passed; 窄回归守卫+data+dataset+phase4 feedback 27 passed (--noconftest 高载标注, 终态以 CI 为准); ruff F,E9 净。
残留: 存量坏行读面跳过不回写不删 (Hughes 已批删, 须备份+清单+CI 绿轮, 本线未删数据)。
未验: CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
