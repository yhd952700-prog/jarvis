# LEAK-CHECK-F 2026-12-28

范围：泄漏残留新形状；leak 首批/b/c/d、redaction 首批/b/c/d、scan/pii 已判定面未重做（leak-e 前任 stale 无活，本批接管），探针只临时目录、假值先实证全中。判定仍归唯一权威 `src/common/redaction.py`（脱敏+自检，REDACTION_VERSION 22→23，升版触发旧日志重扫）+ `src/common/leak_scan.py`（导出闸独立规则，规避视图独立实现不复用 redaction）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：编码/空格标签三面漏、命令形口令整段落盘、导出闸规避视图缺同形/组合/bidi/实体。

## 真缺陷与修复

1. **编码首字母/空格拆分标签三面漏**：`&#112;assword=`、`%70assword=`、`\u0070assword=`（含 JSON 转义键）、`p a s s w o r d =`、`t o k e n =` 此前脱敏不遮、自检假干净、导出闸零命中。现编码解码认首字母（后跟字母串+赋值符才解，`&#112;aragraph` 不动）、已知凭据词空格拆分折回（`p a s s the salt` 不动），三面同判。
2. **导出闸规避视图缺口**：同形字 `pаssword=`、实体分隔符 `password&#61;`、组合标记 `passw\u0301ord=`、bidi `pass\u202eword=` 脱敏已折但导出闸零命中。现 leak_scan 独立规避视图补同形折叠、组合/bidi 插入剥离（NFKC 合成前）、编码解码、空格标签折回。
3. **标点拆分令牌**：`s,k-…`/`s(k-…`/`s.k-…` 三面漏（distill 判定面已认）。现三面同判。
4. **命令形口令整段落盘**：`sshpass -p/-p<pass>`、`curl/wget -u user:pass`、`mysql -p<pass>`、`docker login -p`、`redis-cli -a`、`mongosh -p`、`htpasswd -b` 此前三面漏。现三面同判；`mysql -p` 提示输入、`--password-stdin`、`curl -u user` 无口令不误伤。
5. **空格标签多词值**：`seed phrase:`（下划线形已判、空格形漏）、`backup codes:` 多词值三面漏。现空格/下划线/连字符同判整行遮，良性状态词（none/configured 等）不误伤。
6. **导出闸厂商/材料缺口**：`xai-`/`gsk_`/`r8_`/`dapi<hex>`/`ya29.` 脱敏已遮但导出闸零命中；minisign secret key 短体（RWR+38）三面漏；BTC WIF 裸私钥三面漏。现导出闸补厂商前缀，minisign 显式标签下阈值 40→16，WIF 形态三面同判。

## 验证

守卫 `tests/test_leak_check_f_20261228.py` 先红 7 后绿 **7 passed**；窄回归 leak 首批/b/c/d/f + redaction 首批/b/c/d + scan 首批/b + pii-e + common/redaction **92 passed / 1 红**（scan 首批 sidecar 稀疏树缺失，补 sparse 后单跑绿，合计 93 绿；`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；裸 64hex 私钥/无前缀厂商令牌/Solana 字节数组形态歧义未纳入。部署注意：REDACTION_VERSION 23 触发旧日志重扫一轮；命令形口令今后遮。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
