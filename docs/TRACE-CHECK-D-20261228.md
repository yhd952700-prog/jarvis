# TRACE-CHECK-D 2026-12-28

轨迹残留新形状核查（trace 首批/b/c 已判定面不重做）。判定仍归唯一
权威 `src/common/tracing_value.py` + `trace_value.py`；填充字形委托
path/principal、解码委托 protocol/threat、敏感键委托 event，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：全隐形 span 名、
QP secret 照骑、同义词敏感键、垃圾前缀藏真行、Unicode 句点端点。

## 真缺陷与修复（探针只临时目录先实证）
1. 填充字形（Hangul/Braille blank、对象替换）照作 span 名/属性值/键、
   错误文本、trace 文本、URL 路径段成全隐形影子。现拒绝/剥离。
2. quoted-printable secret（`=73k-…`）照骑 span 名/属性/错误/URL 路径。
   现解码同判拒绝；实体/百分/转义/Unicode 连字符同口径。
3. 同义词敏感键 database_url/connection_string（含实体拼写）照骑
   属性/repr/URL 查询。现委托 event 权威同判 REDACTED；
   token_count/country_code 保留。
4. 属性表/ id 列表垃圾前缀吃光原始帽，藏掉真属性/真 id。
   现有界宽扫收集判定项至帽。
5. OTLP 端点 Unicode 句点（localhost。/127。0。0。1）、实体主机、
   hex IP（0x7f.0.0.1）、填充字形主机、secret 路径段照收。
   现拒绝；localhost/127.0.0.1/下划线内网名保留。

## 验证
守卫 `tests/test_trace_check_d_20261228.py` 先红 4 后绿 4；窄回归
trace a/b/c/d+tracing 25 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删
数据）。Unicode 句点/实体/hex-IP 端点、填充字形标签、QP secret、
同义词敏感键今后拒绝/脱敏。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真 exporter 账号。
