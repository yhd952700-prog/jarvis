# VERIFIER-CHECK-B 2026-12-28

范围：Verifier 残留新形状；verifier 首批（content-only 零查满分、空/symlink claimed、篡改 success/error、影子判据合并）已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/executor_value.py`（编码解码委托 protocol、实体委托 grant、填充委托 path、secret 委托 distill，不另立副本）。24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠，本批还账点：影子拼写 claimed 缺失文件照成功、编码 content 自证。

## 真缺陷与修复

1. **影子/编码 claimed artifact 被忽略**：只有 exact `written`/`path`/`file` 被查，`Written`/`WRITTEN`/`writt&#101;n`/`writt%65n`/填充字形/`written=20`/`ｗritten` 声明缺失文件、旁 status 匹配照 SUCCESS，`artifact_path_from_output` 同读无 artifact。现唯一权威 `claimed_artifact` 影子/编码同判，exact+影子同键重复须一致，影子声明真文件仍证明。
2. **垃圾类型 claimed 被忽略**：`written` 为 list/dict/int/bool（output 或 expected 任一面）照忽略 SUCCESS。现非 None/空的垃圾 claimed 读无效声明 FAILED；`None`/`""` 诚实无 artifact 标记保留。
3. **编码 content 判据自证**：`cont&#101;nt`/`cont%65nt`/`cont=65nt` 躲保留键检查、output 回声同键照 SUCCESS 零文件查。现编码键解码归一真字段（`stat&#117;s` 读 `status`），编码 content 无 artifact 读 FAILED。
4. **无效判据键回声成功**：填充字形 `staㅤtus`、实体 `alice&ampbob`/`caf&eacute;`、注入 `alice;bob`/`alice|bob` 判据键 output 回声照 SUCCESS。现留一行永不匹配判据（删行会抬分），`system.status`/`llama3:8b`/`AT&T`/café/`a=b` 保留。
5. **evil 钩子崩判定**：evil `__bool__` 崩 `artifact_currently_exists`，evil success 属性/缺 task/result 崩 `verify()`。现 fail-closed FAILED/False，absent/空 exact 文本仍读 None。

## 验证

守卫 `tests/test_verifier_check_b_20261228.py` 先红 5 后绿 5；窄回归 verifier 两批+execution/executor 守卫批 40 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：影子/编码 claimed 今后同查、垃圾 claimed 类型今后 FAILED、编码判据键今后读真字段、无效判据键今后永不匹配。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
