# VERIFIER-CHECK-C 2026-12-28

范围：Verifier 残留新形状；verifier 首批/b（exact/影子/编码 claimed、content-only 零查、空/symlink、篡改 success、无效判据键）已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/executor_value.py`（命名空间委托 compliance/mascot、影子委托 retention，不另立副本）。24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠，本批还账点：命名空间/leet claimed 缺失文件照成功、多 claimed 只查第一个、影子重复 output 矛盾照成功。

## 真缺陷与修复

1. **命名空间/leet/包裹 claimed artifact 被忽略**：`account:written`/`human密written`/`tenant:file`/`writt3n`/`wr1tten`/`【written】`/`w.ritten`/`written。`/`written#`/`@written` 声明缺失文件、旁 status 匹配照 SUCCESS，`artifact_path_from_output` 同读无 artifact。现唯一权威 `_reserved_shadow_key` 同判（命名空间委托 compliance `_namespace_rest` + mascot 同义词词干、影子委托 retention `shadow_word` + vocab copies 补 1-as-i）；影子声明真文件仍证明，`read:docs`/`llama3:8b`/`system.status`/`token_count`/`author` 保留。
2. **leet/命名空间 content 判据自证**：`c0ntent`/`c.ontent`/`content。`/`account:content` 躲保留键检查、output 回声同键照 SUCCESS 零文件查。现保留键影子拼写规范化真字段，content 无 artifact 读 FAILED，真文件读回匹配仍 SUCCESS。
3. **多 claimed 只查第一个别名**：`written` 真文件旁 `path`/`file` 缺失照 SUCCESS（任一顺序、期望别名回声同），content 只对第一个别名查。现 `claimed_artifacts` 全量判定、kernel 逐份证明存在且 content 逐份匹配；同一文件多别名保留。
4. **影子重复 output 矛盾被忽略、evil str key 匹配**：`status: ok` 旁 `Status: bad`（编码/leet/包裹/命名空间拼写同）照 SUCCESS，一字段两答案；evil str 子类 key 靠 hash/eq 匹配 exact 判据。现 `criteria_actual_or_empty` 影子重复矛盾删行读 missing、一致重复保留、只 exact str key 匹配，reserved 影子键规范化真字段。

## 验证

守卫 `tests/test_verifier_check_c_20261228.py` 先红 4 后绿 4；窄回归 verifier 三批 + execution-check-b + executor-check-f 24 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间/leet claimed 与 content 今后同查、每个 claimed 别名今后都要证明且 content 逐份匹配、影子重复 output 矛盾今后不匹配。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
