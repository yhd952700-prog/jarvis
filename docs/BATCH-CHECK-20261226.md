# BATCH-CHECK 20261226
批处理核查：判定扩入既有唯一权威 `src/common/batch_result.py`（不另建 batch_value）。
范围：批量结果条目/汇总/文案、工具批量执行、任务批量网关面、批量雇佣内部面。CheckpointedBatch 归 checkpoint-check、chunk/batch.chunked TS 判定、image_batch 判定未重做。
真缺陷：未知 status 汇总读 success 且计数和≠total；list/bool/换行巨 id、list error repr、retryable="false" 读可重试；summarize 裸串/字典崩、缺 retryable KeyError、重复 id 重试重复；summary_text 负数/不一致计数照报；batch_execute 裸串/坏条目在副作用中途崩、stop_on_error="false" 真值停批、timeout 垃圾、空批 all_succeeded 真、BatchResult 计数不一致照收；任务批量 id/负责人字段无界 str() 化；批量雇佣裸串逐字/非 dict 崩、agent_count 强转截断、agent_types/capabilities 裸串逐字、role list repr。
修复：条目 id 只认 int（非 bool）/单行≤256 文字，error 文字≤2000，retryable 真 bool；summarize 只认有界列表、逐项重判、重复 id 拒绝、status 由计数派生（仅 skipped=partial）；summary_text 先验计数/总和/status 一致；batch_calls_or_raise 先全判后执行（calls 有界、条目二元、工具名/params 形状、stop 真 bool、timeout 有限 0<≤3600），BatchResult 构造验计数与结果一致、空批不算全成功；任务批量先判 id 列表与字段界/换行/deferred 真 bool 再动台账；批量雇佣容器有界、坏条目逐条 failed 不崩整批、不强转。
残留：存量坏结果不回写；批量雇佣 agent_types/capabilities 元素判定仍归下游校验；任务批量 openapi 模型界未动（handler 判定）。
