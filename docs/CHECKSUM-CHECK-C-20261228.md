# checksum-check-c 20261228

范围：校验和残留新形状；checksum 首批、hash、backup a–g
已判定面未重做，探针只临时目录先实证。判定仍归唯一权威
`src/common/checksum_value.py` + `hash_value.py`（secret 委托
distill `secret_shaped`，备份 checksum 委托 hash 权威）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：evil
子类双 strip 骑行、etag 垃圾形状、备份垃圾 checksum。

真缺陷与修复：
1. evil str 子类 `strip()` 两次答不同（先真摘要、后 secret/
   另一摘要），md5/sha1/sha256/Content-MD5/etag 判定把第二
   次答案当判定结果骑行。现 exact str、单次 ASCII strip；
   NBSP/全角空白填充不再是摘要拼写。
2. etag `W/`、`""`、`W/abc`、`a"b`、`*`、secret 形、PUA/
   替换符照作校验器骑行；小写 `w/"abc"` 同一校验器读垃圾。
   现形状 exact、secret 拒绝、小写弱前缀归一 `W/`。
3. 备份 checksum 任意无空白文本（`hello`/`abc123`/63 位/
   `sha256:` 前缀）照进记录，大写同摘要不归一校验永误判。
   生产者只有 sha256，现委托 hash 权威只认真摘要归一；
   comprehensive 旧期望 `abc123` 配套改真摘要（断言不降）。
4. If-None-Match `W/ "abc"`（弱前缀带空格）误命中 304，
   列表内 `*` 误命中；跨设备 snapshot 只认 exact 不认弱/
   列表。现唯一权威 `etag_matches`，console 与 cross_device
   双面委托，`*` 只许单独出现。

验证：守卫 `tests/test_checksum_check_c_20261228.py` 先红 4
后绿 4；窄回归 checksum 首批+c+hash+backup f/g 26 passed
1 skipped（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净（comprehensive 旧未用 import 既有，非本批）。

残留：存量坏行读面归空/拒绝不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。部署注意：非 sha256 备份 checksum
今后拒绝/归空，secret 形 etag 拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 Box/Medium 账号。
