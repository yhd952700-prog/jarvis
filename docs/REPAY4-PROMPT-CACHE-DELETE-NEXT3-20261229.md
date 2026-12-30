# 还账第4条 next3：真删 deprecated prompt_cache 面

- 真删：`src/model_gateway/prompt_cache.py` 1207 行。自认 deprecated/未接线（S3-5 裁定）：精确命中结构性≈0、SemanticCache 伪 embedding 误命中、PromptDiskCache pickle 明文落盘无隔离。
- 唯一权威：厂商 prompt caching 已接线 `src/ai/providers.py`（cache_control / prompt_cache_key / 四元记账），不另造第二缓存。
- 证据：2026-12-30 git grep 零 import、零测试引用；守卫 `tests/test_repay4_prompt_cache_delete_guard.py` 先红2后绿（--noconftest 标注）。
- legacy 三面 `/v1/spaces|team|employees` 本体活接口、调用方仍在，不硬删，迁完才删，认欠。
- 合本地不算还账：未推公开、CI 未验，半成品标欠账。
