# KNOWLEDGE-CHECK-E 2026-12-27

范围：knowledge 残留面（authority 登记表、pii/security
名单与默认策略）。knowledge-check/b/c/d、sweep2、
bound-scope、TS 判定核心未重做，探针先实证。

唯一权威扩 `src/common/knowledge_value.py`
（judged_roster/judged_store_copy）；pii `_str_list` 改委托，
不再自有副本。

真缺陷与修复：
1. authority 返回登记表活 dict，调用方改 role/id 直接篡改
   登记表；垃圾 store_id 原样回吐进 KeyError。现只回副本，
   垃圾中性报错，垃圾 role 读空。
2. pii/security 名单篡改成裸串后子串匹配放行（"ali" 过
   "alice" 名单）、dict 名单按键匹配。现检查时复判名单，
   裸串是一个条目，垃圾形状 fail-closed 拒绝。
3. security evil user.id 属性崩且原文回吐。现中性拒绝。
4. 默认 pii 策略篡改成垃圾对象崩脱敏、子类策略假脱敏
   原文放行。现只认精确 KnowledgePiiPolicy，篡改重建、
   子类 set 拒绝。

验证：守卫先红 7 后绿 7 passed；回归 knowledge
guards+b+c+d+pii+sweep2 共 48 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
