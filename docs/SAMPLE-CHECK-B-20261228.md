# SAMPLE-CHECK-B 20261228

范围：采样残留新形状；sample 首批 20261227、data/dataset
a/b 已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/data_value.py`（secret 委托 redaction
`contains_secret` + grant `_split_secret`、影子折叠委托
principal `shadow_fold_text`），不另立副本。24 家嘲讽按
Hughes 令常开到变态真狠，本批还账点：原文 secret 进训练
文本、判定烧 26 秒、样本表无界。

真缺陷与修复：

1. **原文/影子 secret 照进训练文本**：`_text_or_none` 只查
   `_split_secret`（其契约是调用方已 exact 扫描），plain
   `ghp_`/`AKIA`/`xoxb-`/Bearer/私钥头照骑 input/context/
   output，全角与西里尔同形字拼写照骑。现 exact +
   NFKC 折叠 + 影子折叠三扫 + 拆分扫描，café/中文保留。
2. **判定烧 CPU**：`_split_secret` 对 20000 字散文逐变体
   重复判定同一候选，单词汇 11.1s、分隔符串 26.1s/字段。
   grant 权威内去重相同变体/候选（判定集合不变、语义
   不变），复测 0.24s / 3.43s。
3. **label 边缘标点第二身份**：`.alice`/`alice.`/`a..b`/
   `!positive` 与裸名并存分裂一类。现边缘非字母数字与
   双点拒绝，`v1.2`/多词/中文保留。
4. **stamp 第二拼写原样存**：空格分隔、小写 z、`+00:00`/
   `-00:00`、无秒、小数零尾、纯日期同一时刻多拼写分裂
   排序/去重。现规范 UTC `Z` 一拼写（偏移换算、纯日期
   读当日零时 UTC）。
5. **样本表无界增长/扫描**：批帽 10000 但总量无帽，三批
   30000 照涨；篡改 50000 行表每次读全表扫描。现总量帽
   `MAX_DATASET_SAMPLES=100000` 原子拒绝超帽添加，读面
   扫描封顶同帽。
6. **survey 文本样本 secret 照出**：`_redact` 只脱敏邮箱/
   电话，答卷里的 secret token 原样进展示样本。现
   redaction 权威判定后替换，邮箱仍 `[已脱敏]`。

验证：守卫 `tests/test_sample_check_b_20261228.py` 先红
（收集错）后绿 5；窄回归 sample a/b + data + dataset
a/b + consent f/h + grant 首批 42 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；survey `min_sample`
bool 读 1 为双引擎事实面，未动。部署注意：含原文/影子
secret 的样本今后拒绝，stamp 读回规范 UTC 拼写，样本表
满 100000 今后明确报错。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真训练管线、survey
sidecar 活体（本机缺 portalocker）。
