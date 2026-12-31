# DISCOVERY-CHECK-G 20261228

范围：发现核查残留新形状。discovery a-f 已判定面未重做；
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/discovery_value.py`，拆分 secret 委托 grant
`_split_secret`、标签形状委托 catalog `_label_shape_refused`，
不新建第二表。24 家嘲讽常开到变态真狠。

## 真缺陷与修复
1. 标点/实体/编码/组合标记拆分 secret：`s,k-`/`sk;`/`s(k-`/
   `ghp,`/`%73k-`/`&#115;k-`/组合标记拼写照骑 display/model/
   protocol/method。现 grant 拆分判定 + 解码副本 + demarked
   同判；`docs/guide: intro`/`rock & roll`/`100% coverage`
   保留。
2. 边缘/穿越/设备 model id：`.alice`/`-alice`/`(alice)`/
   `a..b`/`alice//bob`/`/alice`/`conin$`/`alice:ads.txt`/
   `c:/alice`/`&#97;lice`/`*` 照作模型。现边缘标点拒绝 +
   catalog 标签形状委托；`org/model:free`/`qwen2.5:3b`/
   `model_v2` 保留。protocol/method 边缘标点同拒。
3. 垃圾前缀藏行：1000 条垃圾后真模型、64 条垃圾后
   generateContent 全被截断藏掉。现扫描封顶 10000、收集
   封顶（模型 1000 / 方法 64），model_hub 四解析面 +
   string_set + ai 面同口径。
4. ai 面不一致：google 方法大小写/全角/垃圾前缀判无 text，
   ollama 垃圾 name 挡住有效 model。现方法判定委托
   discovery_value、ollama 判定回退，与 model_hub 面一致。
5. 拆分/编码 Key 回显：上游错误里 `sk- <token>`/`s,k-`/
   实体/百分编码/base64 回显不脱敏。现解码+demark+compact
   alnum 对账（含 base64/hex 形），命中整段 `[redacted]`。
6. 空/编码主机标签借 loopback：`localhost..`/`.localhost`/
   `sub..localhost`/`127.0.0.1..`/`%6cocalhost`/
   `%31%32%37.0.0.1` 读 loopback。现失败关闭读 private；
   numeric 空标签 `1..2.3` 读数字垃圾。真 localhost /
   sub.localhost 保留 loopback。

## 验证
守卫 `tests/test_discovery_check_g_20261228.py` 先红 6 后绿 6；
窄回归 discovery d/e/f/g+guards+catalog-h+calendar-g
44 passed（`--noconftest` 高载标注，终态以 CI 为准）；
preview 真 HTTP 5 红在基线树同红（环境/负载，非本批）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：边缘标点/穿越/设备
model id 今后拒绝，百分编码主机今后读 private，拆分/
编码 Key 回显整段脱敏。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真上游账号。
