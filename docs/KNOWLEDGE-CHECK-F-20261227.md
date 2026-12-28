# KNOWLEDGE-CHECK-F 2026-12-27

范围：knowledge 残留面（企业知识库 service 入口/篡改行形状）。
knowledge-check/b/c/d/e、sweep2、bound-scope、TS 判定核心未
重做，探针只临时目录先实证全中。

唯一权威扩 `src/common/knowledge_value.py`
（judged_version_or_none/judged_max_chars/
judged_visibility_or_private/clean_version_meta）；天数判定
委托 expiry_value.days_window_or_none，不另立副本。

真缺陷与修复：
1. 版本视图泄漏本机 file_path：get_document versions 与
   get_version 原样带磁盘绝对路径。现投影判定，file_path 与
   extracted_text 永不离开 service，计数/文本全判定。
2. 垃圾 version/max_chars：bool 读版本 1、容器 int() 崩、
   负 max_chars 负切片丢尾。现 version 只认 exact int，
   垃圾中性 404；负 cap 读 0，垃圾读默认。
3. clear_expiry="false" 真清过期。现只认真 True。
4. 垃圾入口形状崩：category/parent 容器 .strip()/SQL 绑参
   崩、expiry_notice_days/expiring days 容器 int() 崩、bool
   读 1 天、ingest_text 容器崩。现中性 422 零回吐。
5. update_category 同名判定漏 space_id：他 Space 同名分类
   误拦并泄漏存在性。现与 create 同口径 Space 隔离。
6. 分类父链成环（篡改行）_descendant_ids/_rebuild 无限循环
   挂死。现 visited 一次。
7. 篡改行崩读者：current_version='false' 崩列表/详情、
   负 chunk_count/size_bytes 照骑、title/doc_key/owner 数字
   崩、visibility 篡改照骑、category 视图容器 description
   骑行。现全判定，visibility 篡改读最窄 private，存量坏行
   只清洗不回写不删。

验证：守卫先红后绿 7 passed；窄回归 knowledge guards
b/c/d/e/f 共 44 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
