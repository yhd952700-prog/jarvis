# VAULT-CHECK-J 20261228
残留面续批（vault a–i、secret、credential 已判定未重做），探针只临时目录假值实证、守卫先红5后绿5。判定仍归唯一权威 src/common/vault_value.py（非 ASCII 分隔委托 grant、保留词委托 principal、影子词委托 retention、标注 PII 委托 redaction、明文字段委托 privacy、数值主机委托 discovery，不另立副本）。24家嘲讽常开到变态真狠，本批还账点：非 ASCII 命名空间/leet 保留第二身份、标注 PII 照骑、dict/fields 影子键、数值主机第二拼写。
1. 非 ASCII 命名空间/leet 保留身份照骑：human密alice/role😀alice/agent€carol、nu11/n0ne/undef1ned/gl0bal_legacy 照作 id/owner/effective/actor/posture 与裸名并存。现拒绝；alice密bob/café/bot:unknown/human:alice/精确 global_legacy 哨兵/裸邮箱保留。
2. 标注 PII/同义词 secret/leet 敏感照骑：身份证号-<号码>/magic_link-<值>/invite_code-<值>/credit-score-750/passw0rd/s3cret/t0ken 照作身份与路径段/键名。现拒绝（段面 copy 扫描关，普通目录名含敏感词保留）；token_count/author/password-manager/magic_link 裸主题词保留。
3. dict/fields leet 影子键：4uthor 旁 author、n4me 旁 name 双存第二字段。现整份/整集拒绝；Name/name 大小写 distinct、author+token_count 保留。
4. 全角 kv/leet 已知 code 读幻影：２ kv 读 0、f1nalized/unavailab1e 与真词并存。现读真词；任意 code 保留原拼写。
5. 数值主机 addr 第二拼写：https://0x7f000001/2130706433/0177.0.0.1/127.1 照收、999.999.999.999 照作 DNS 名。现拒绝；127.0.0.1/vault.example.com/localhost 保留。
验证：守卫5绿；窄回归 vault a–j+log-redaction+sweep2 66 passed/1 红（sweep2 passphrase 轮换红为 secret-check-i 路径标注判定与 pytest tmp 目录名基线冲突，非本批引入，diff 只 vault_value；--noconftest 高载标注，CI终态为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮，本线未删）；真 Vault 集群/真账号/Windows/CI终态/常驻旧树未验。
部署注意：非 ASCII 命名空间/leet 保留/标注 id/actor/posture/段、dict/fields 影子键、数值主机 addr 今后拒绝，全角 kv/leet 已知 code 今后读真词。
