# CHAOS-CHECK-B 20261227

范围：混沌残留面——报告时间戳/编号、detail/evidence 文本内容、
状态与证据一致性、report/scenario verdict 回填、历史重放；
chaos-check（账本形状/counts）、drill-check-b（场景证据/子进程/
磁盘走）已判定面未重做。探针只临时目录先实证全中。判定唯一
权威 `src/common/simulation_value.py`，secret 文本委托 redaction
`contains_secret`。

## 真缺陷与修复

1. **垃圾/倒置时间戳 + secret 文本编号照入账**：started_at
   非时间、finished 早于 started、drill_id 为 secret 文本全照收
   进账本/审计/前端。现 drill_id 只认 uuid hex 16 位，时间戳
   只认带时区 ISO 且 finished>=started、跨度<=1 天。
2. **secret 文本内容骑行**：此前只拒 secret 键名，detail 与
   evidence 值里的 secret 形态文本照进账本。现 `_chaos_text`
   经 `contains_secret` 判定；场景异常脱敏后仍含 secret 形态
   时只留异常类型，不丢整份报告。
3. **状态/证据不一致照收**：passed 带 error 证据/空证据、
   failed 无 error 证据或 detail 写通过文案全照收。现与发出
   形状对账：passed 证据非空无 error，failed 证据恰为
   {error} 且 detail 为固定失败文案。
4. **空状态假 ready / 篡改状态静默计数**：report verdict 空
   statuses 读 tier ready，bogus 状态静默算 failed。现非空
   已知状态（passed/failed）才过；报告判定仍 exact 四场景。
5. **scenario verdict 事实不判定**：failed="false"、error_len
   负数、elapsed 天文（duration 报告判定会整份拒）照过。现
   旗标 exact bool、error_len 有界、elapsed 有限且
   <=3,600,000ms。
6. **重放同一报告膨胀计数**：同 drill_id 记录两次 count=2。
   现历史按 drill_id 去重（最新一份胜），重放不膨胀。

存量坏行读面跳过不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

## 验证

守卫先红 6 后绿 6 passed；窄回归守卫+chaos/drill/simulation
前批+backend-d+dual chaos 39 passed / 1 红为稀疏树缺
settings-island.tsx 既有环境（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
