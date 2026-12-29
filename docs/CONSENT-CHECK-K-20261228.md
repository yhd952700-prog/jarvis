# CONSENT-CHECK-K 2026-12-28

同意残留影子形状核查续批 k。判定仍归唯一权威
`src/common/grant_value.py`，不另立副本。探针只临时目录先实证全中；
consent a/b/c/f/g/h/i、grant a–l、gdpr 已判定面未重做。
24 家对手嘲讽按 Hughes 令常开到变态真狠，本批还账点：
命名实体第二身份、注入分隔第二身份、C1 控制符照骑审计。

## 真缺陷与修复

1. **命名 HTML 实体身份**：principal 形状权威只列少数实体
   （`&amp;`/`&copy;` 等），全 HTML5 集其余照骑——
   `alice&sol;bob`、`alice&colon;ads`、`alice&commat;bob`、
   `alice&Tab;bob`、`alice&NewLine;bob`、`caf&eacute;`、
   legacy 无分号 `alice&copybob`/`alice&ampbob` 照作同意
   身份/scope/map，裸名撤回撤不到。现 `_named_entity_shadow`
   按 HTML5 实体集判定拒绝；散文裸 &（`fish & chips`、`AT&T`）
   与未知名字（`&unknownbob` 解码为自身）保留。
2. **注入分隔身份**：`alice;bob`、`alice|bob`、`alice<bob`、
   `alice>bob`、`alice?bob`、`alice#bob`、`alice,bob` 照作
   同意身份，下游列表/日志一拆为二；assignment/protocol
   权威已拒同一集合。现拒绝；邮箱、模型冒号 `llama3:8b`、
   `o'brien`、空格 purpose 保留。
3. **C1 控制符照骑审计**：reason/evidence 拒 C0/DEL/bidi
   却放行整段 U+0080–U+009F，含 NEL（U+0085 换行）与
   CSI（U+009B 终端转义）。现 `_c1_control` 两面拒绝；
   café、UA、IP 保留。

## 验证

守卫 `tests/test_consent_check_k_20261228.py` 先红 3 后绿 3；
窄回归 consent g/h/i/k 13 passed、grant h/i/j/k/l 20 passed
（`--noconftest` 高载标注，终态以 CI 为准；全 consent/grant
一跑 OOM 后分片复跑，consent 首批–f 分片 52 passed/7 红，
抽查 f 影子身份红在前任 j 树基线同红、gdpr-g 两红为稀疏树
缺 sidecar，均非本批）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

## 残留与部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）。命名实体/注入分隔同意身份、C1 控制符 reason/evidence
今后拒绝，存量此类行读无效；purpose 含逗号/分号等注入分隔
今后须改写。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
