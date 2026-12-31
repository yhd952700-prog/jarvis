# KNOWLEDGE-CHECK-C 2026-12-27

范围：网关知识上下文（src/gateway/knowledge_context）+ 知识工具面
（src/knowledge/tool）残留形状。knowledge-check/b、sweep2、
bound-scope、双引擎 knowledge-gate TS 核已判定，未重做。探针先实证。

唯一权威扩 `src/common/knowledge_value.py`
（judged_identity_or_empty/judged_score_or_none/judged_count_or_zero/
judged_qualified_indices/clean_knowledge_source/clean_knowledge_hit，
旗标委托 upgrade_value.judged_flag）。

真缺陷与修复：
1. enabled="false" 照常检索、status enabled="false" 真值放行、
   reason 容器 repr 进用户文案、status/result 非 dict 崩整轮。
   现旗标只认真 True（enabled None 仍自动），垃圾 fail-closed 降级。
2. verdict 篡改：未知 reason KeyError 崩、thresholds 敏感键骑行
   diagnostics、qualified_indices 负数回绕注入/越界崩/bool/裸串。
   现 reason 白名单兜底、thresholds 清洗、下标判定。
3. 命中容器 doc_id/text/score/chunk_index repr（含 secret）进
   system prompt 与 sources。现 clean_knowledge_source 判定，
   容器文本不注入。
4. _scope_for_principal/_tool_scope/_resolve_context 容器
   principal/space str() repr 铸命名空间、假 owns_legacy。
   现身份判定，垃圾读空 fail-closed。
5. public_metadata used="false" 读 True、容器字段 repr/崩、
   sources 裸串逐字拆、diagnostics 非 dict 崩；_text_fact 容器
   repr 码点进 IPC；_decode_value 篡改 codepoints/int 崩。
   现全判定清洗。
6. 工具面 text/query/title 容器 AttributeError 崩；outcome/hits
   篡改容器 document_id/chunks/score/metadata 敏感键骑行、
   deduplicated="false" 假去重。现入口判定中性 ValueError、
   结果面清洗。

验证：守卫先红 6 后绿 6 passed；回归 context+guards+b+
bound-scope+tool 30 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删坏行，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真 embedding。
