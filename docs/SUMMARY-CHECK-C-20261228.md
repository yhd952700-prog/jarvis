# SUMMARY-CHECK-C 2026-12-28

摘要残留核查续批 c。summary a/b 已判定面（信封/secret params/
容器回吐）未重做；探针只临时目录假值先实证全中。判定仍归唯一
权威 `src/common/summary_value.py`，保留身份委托 principal 权威、
Windows 别名/形状委托 path 权威、secret 形状委托 session 权威，
不另立副本。24 家嘲讽常开，本批还账点：健康摘要的 Space 还能
换个拼写把账本劈成两份。

## 真缺陷与修复

1. **Space 第二身份**：`agent:alice`/`human/alice` 命名空间、
   `null`/`global_legacy` 保留、`CON`/`con.txt`/`alice.` Windows
   别名、`a/b`/`../alice` 路径、bidi/私用区/行首组合标记影子、
   secret 形与分隔拆分 secret 照作健康摘要 Space，与裸名并存
   劈账本。现拒绝；`alice`/`café`/中文保留。
2. **source 影子/secret**：secret 形、bidi、私用区、行首标记
   照骑来源标签进账本/导出。现拒绝；`manual`/`Apple Watch`/
   café 保留。
3. **不可能的 recorded_at**：9999/2101/0001 年、`T99:99`、
   `T25:61:61`、偏移 `+99:99` 照作摘要日。现年份 1900–2100、
   时分秒与偏移真校验。
4. **evil 容器与 -0.0**：evil str 子类 `strip` 崩判定抛 secret、
   evil dict `get` 崩 `summary_point`、evil metrics `__contains__`
   崩 metric；`-0.0` 作零的第二拼写进去重键。现 exact 类型/
   dict.get/异常 fail-closed，`-0.0` 归一 `0.0`。

## 验证

守卫 `tests/test_summary_check_c_20261228.py` 先红 4 后绿 4；
健康账本真流程临时目录回归（add/duplicate/daily/FHIR/
命名空间拒绝/delete）通过；ruff F,E9 净。窄回归标注
`--noconftest`，终态以 CI 为准。

## 残留/部署注意

存量坏行读面跳过、不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。命名空间/别名/保留 Space、影子/
secret source、不可能日期今后拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
