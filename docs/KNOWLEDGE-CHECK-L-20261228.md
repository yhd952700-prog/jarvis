# KNOWLEDGE-CHECK-L 2026-12-28

接管停线 k stale claim（心跳约 4.8 小时、journal 停线，release superseded 后同 key 重 claim）。探针只临时目录假值先实证；knowledge a–j、recall/memory 已判定面未重做。判定仍归唯一权威 `src/common/knowledge_value.py`（敏感键委托 privacy 明文字段、影子词委托 retention、行键身份委托 catalog 解码 squash、身份委托 principal，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. **同义词/leet 敏感元数据键照骑**：`magic_link`/`invite_code`/`reset_code`/`verification_code`/`p@ssword`/`passw0rd`/`s3cret` 照进 metadata，privacy 面早已拒绝。现委托 `_is_plaintext_field`；`author`/`token_count`/`country_code` 保留。
2. **覆盖线身份第二账本**：`a̶lice` 照作 scope/roster 身份与裸名并存。身份改委托 principal 权威（overlay/变体/命名空间/保留全拒，ADS 后缀本面补拒）；café/llama3:8b 保留。
3. **邮箱身份被拒（基线回归）**：`alice@example.com` 被 grant single-line/secret 形状读成 PII secret 拒绝，与 principal-check-o/knowledge-check-j 保留定版矛盾，j 守卫在 integration 基线红。principal 权威裸邮箱豁免 secret 判定（PII 非凭据），knowledge 身份委托 principal 后邮箱保留。
4. **包裹/leet 可见性与枚举读幻影**：`[enterprise]`/`enterprise。`/`«enterprise»`/`enterpr1se` 读 private，`[active]`/`act1ve` 枚举拒绝。现影子词委托 retention + leet 折叠读真词，垃圾仍 private/拒绝。
5. **垃圾前缀藏真行**：1001 个敏感键吃光 metadata 1000 切片藏住 author，10001 垃圾 roster 行藏住 alice，100 垃圾 index 藏住真 index。现宽扫 100000 只收判定行至帽。
6. **影子行键读空**：`[doc_id]`/`doc_id。`/`[id]` 存量行在 hit/source/version 面读空。现 `_row_field` 一字段一身份，exact 键旁影子拼写 exact 胜。

## 验证
守卫 `tests/test_knowledge_check_l_20261228.py` 先红 5 后绿 6（邮箱守卫后加）；窄回归 knowledge guards+b–h+j+l+context+sweep2 68 passed/1 红（j 邮箱基线红，修后 j+l 12 passed），tool-bound+f 补 sidecar 稀疏后 11 passed（此前 8 failed/7 errors 全 sidecar 缺失基线），principal-o+actor-d 9 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；纯标点正文是既有契约，未自创最少内容门槛。部署注意：同义词/leet 敏感键今后丢弃，覆盖线身份拒绝，包裹/leet 可见性/枚举读真词，影子行键读真字段，裸邮箱身份保留。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/embedding。
