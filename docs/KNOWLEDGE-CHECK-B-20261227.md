# KNOWLEDGE-CHECK-B 2026-12-27

范围：企业知识残留面（src/ai/knowledge service/store/memory）。
bound-scope、sweep2 bounds、knowledge-check scope/metadata、memory-check
知识记忆面已判定，未重做。探针先实证。

唯一权威扩 `src/common/knowledge_value.py`
（judged_text_or_empty/judged_tags/judged_confidence/judged_db_flag）。

真缺陷与修复：
1. Viewer 直构容器 principal/space repr 匹配并落 Space 命名空间、
   裸串 subtree 子串授权、is_root "false" 真值。现判定，
   垃圾 principal/owners 空、is_root False、垃圾 space 不可达哨兵。
2. _clean_title/_clean_identifier/_normalize_doc_key/
   _normalize_visibility/_normalize_scope 容器 str() repr
   （含 secret）入标题/标识/文档键。现非真文本中性 422 不回吐。
3. tags dumps/loads 容器/数字 str() repr 落盘回吐。现只认真文本项有界；
   存量坏行只清洗不回写。
4. 分类 system "false" 真值成系统分类、created_by 容器 repr 匹配；
   DB system=1 合法保留（judged_db_flag 只认 True/1）。
5. description 容器 repr 入库；镜像 deduplicated/deleted "false"
   假成功、异常原文 reason 骑行。现判定、reason 只留类型名。
6. memory content/title 容器崩/repr、confidence bool/NaN/inf/串照收、
   claim space/memory id 容器 repr 入 SQL。现全判定。

验证：守卫先红 4 后绿 6 passed；回归 guards+sweep2+space_converge
20 passed、4 红 stash 前后同红既有（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写（Hughes 已批删坏行，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
