# ARTIFACT-CHECK-B 2026-12-27

范围：产物残留 exact/secret/无界形状；artifact-check 首批
（报表/CLI verdict 回填、artifacts-CLI 适配信封）、index a/b
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/artifact_value.py`（secret 形委托
`session_value.secret_shaped_text`）。

## 真缺陷与修复
1. 计数/cap 垃圾崩：`exact_int_or_none(minimum="x")`、count/top/
   record_count 为 str/bool 时比较裸崩或 bool 当 1。现全 exact
   有界判定，latest_indices 须 exact int 集且在界内。
2. cleanup evil-eq outcome 骑行 tuple 成员判定；execution/path/
   hash 编码 id 无界（999999 照收）；latest_version=0；同一
   stale/execution/path/hash 建议重复双计。现 exact str、编码
   id 以 record_count 为界、latest_version>=1、建议身份唯一。
3. CLI kind 不可哈希崩（list/dict 进 dict.get）；source/handler
   evil-eq。现 exact str 先行。
4. 记录 secret/bidi 骑行：secret 形 task/execution/source/
   recorded_at、bidi path、evil/bool size、version=0、垃圾
   sha/seq、穿越 path、abs_path 在工作区外、重复 artifact_id/
   (workspace,path,version) 全照进报表/JSON。现 `_judged_records`
   全字段判定（空 recorded_at 存量兼容、realpath 包含判定）。
5. verdict 不对账：latest 可回填旧版本冒充最新；usage
   largest 可少给/乱序、directories 乱序；cleanup
   reclaimable/execution/path/versions/latest_*/hash/size_each/
   keep/statuses 可编造。现与 staged facts 逐项对账，
   largest 计数须恰 min(top, kept)。

## 验证
守卫 `tests/test_artifact_check_b_20261227.py` 先红 4 后绿 4。
窄回归与 ruff/premerge 见 journal（--noconftest 高载标注，
终态以 CI 为准）。存量坏行读面拒绝不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
