# SEARCH-CHECK-C 2026-12-27 搜索核查续批 c

范围：search-check-b 之外的搜索残留面——工作记忆 search/get_by_tag、
内核 search_memory 工具、跨 Bot 记忆搜索、三库合并搜索（files）。
探针先实证。判定扩唯一权威 src/common/search_value.py
（新增 search_tags_clean）。

## 真缺陷与修复
1. 工作记忆空 query 全返、容器 content repr（含 secret）可搜、
   裸串 tags 子串命中。现空/垃圾空结果、只搜真文本、tags 精确判定。
2. 内核 search_memory 容器 query/principal/scope str() 化、
   value/tags 容器回吐。现全判定、只回判定文本。
3. 跨 Bot owner 容器崩 sqlite、space 容器 repr 进 SQL。
   现身份判定 fail-closed，_bot_id_of_entry 只认判定 tags。
4. 三库合并异常原文（含 secret）进 note、result 非 dict 崩、
   message 容器 repr、category_path 容器下发。现只留类型名、
   非 dict 诚实 unavailable、文本判定清洗。

## 验证
守卫 tests/test_search_check_c_20261227.py 先红5后绿5
（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净。
回归 search-check-b 4/5，1 红为 memory-check 改构造后既有红。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI绿轮）。
未验：CI终态/全量conftest/常驻旧树/Windows真机/真账号。
