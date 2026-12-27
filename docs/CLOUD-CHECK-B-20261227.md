# CLOUD-CHECK-B 20261227
cloud-check 首批 + snapshot a/b/c 已判定面未重做，本批查残留面，探针先实证。
判定扩唯一权威 `src/common/cloud_value.py`（restore 结果/上传文本脱敏）与 `src/common/snapshot_value.py`（stored meta 清洗）。
1. 假上传：包体缺失/损坏/meta 串号时 provider 照调、ok 照报 uploaded。现上传前流式核 size+sha256+meta 身份，对不上零调用 provider 如实 failed。
2. 上传结果文本骑行：message/url 里 token= 明文照回。现 redact_text 脱敏后回。
3. 恢复假成功/骑行：import 返回 ok=false 照加 restore_mode 回、token/嵌套/manifest/token_policy 骑行、5000 字口令照过、actor 不 strip。现口令 8-256 判定、actor strip、结果白名单（ok 真 True 才算成功，计数/报告判定整数，notice 脱敏）。
4. 创建半成品：meta 写失败留孤儿包且原始 OSError 路径回吐。现清 partial 包+清单，中性 500，无事件。
5. 无界读/原始 meta 骑行：settings/meta 整读无上限，list 原样回 token/十万字 label，settings 写失败原始路径回吐。现 settings/meta 1MiB 有界读，stored meta 白名单清洗，settings 写失败中性错清 tmp；load 先 stat 对账再读包。
验证：守卫先红 7 后绿 8 passed；回归 cloud 首批+b+snapshot a/b/c 31 passed（--noconftest 高载标注，终态以 CI 为准；旧 cloud 夹具 sha 改真包校验）。
未验：CI 终态、全量 conftest、常驻旧树、真云盘 provider、真账号恢复、Windows 真机。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
