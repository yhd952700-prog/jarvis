# CONTEXT-CHECK-F 20261228

范围：上下文残留新形状；context a–e2、personal 已判定面未重做。
探针只临时目录先实证。判定仍归唯一权威
`src/common/context_value.py`（身份形状委托 principal 权威、
命名实体委托 grant 权威、非 token 键委托 journal 权威，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 实体/编码/注入身份照骑：`alice&ampbob`/`alice&copybob`/
   `alice&#97;`/`%61lice`/`alice&sol;bob`/`alice;bob` 等照作
   principal/key/device/bounded id。现拒绝；`fish & chips`/
   `AT&T`/`100% coverage`/café/`llama3:8b` 保留。
2. 边缘/穿越/ADS 身份照骑：`.alice`/`-alice`/`_alice`/
   `alice..bob`/`alice::bob`/`(alice)`/`alice:ads.txt`/
   `alice/../bob`/`conin$`。现拒绝。
3. 编码影子词汇读错词：channel `l&#97;n` 读 local、
   source `confirm%65d` 读 explicit。现解码后读真词。
4. 垃圾前缀藏真条目：profile dict 1000 垃圾键藏 ok、
   interests 1000 纯标点藏 music。现扫 10000 至输出帽 1000，
   非 token 键不占帽；UserProfile prefs/facts/rels/items 同口径。
5. 敏感同义词照骑：backup_code/access_key/master_key/
   recovery_key/auth_code/verification_code/one_time_code/
   apikey2。现丢弃；country_code 保留。
6. 编码 secret 照骑 prompt：`%73k-…`/`sk&#45;…`。现解码判定拒绝。

## 验证
守卫 `tests/test_context_check_f_20261228.py` 先红 6 后绿 6；
窄回归 context a/b 12 + c/d/e/f+personal 30 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：实体/编码/注入/边缘身份今后拒绝，
编码 channel/source 读真词。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
