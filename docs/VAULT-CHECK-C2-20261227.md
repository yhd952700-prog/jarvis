# VAULT-CHECK-C2 20261227
残留面续批（vault-check-b/c、20261227 transit、secret、credential 已覆盖面未重做），探针先实证、守卫先红6后绿6。判定扩唯一权威 src/common/vault_value.py（vault_code/vault_claim_ids/vault_needles/vault_finalize_result）。
1. claim_ids 裸串逐字拆：release/complete/finalize "abc" 拆 a/b/c 送审批服务，int 崩，容器 id/agent 骑行，release 回包裸串拆字。现裸串一个 id、垃圾丢弃去重、回包判定。
2. finalize 假成功：ok="false" 读真、缺 ok KeyError、outcome/states 容器骑行。现 ok 只认真 True、垃圾 fail-closed unavailable、states 只留 id->code。
3. scrub 裸串针逐字拆：secrets="abc" 把每个 a/b/c 全掩。现裸串一根针，垃圾针集读空不崩。
4. inject claimed 骑行/崩：claim_id/字段值容器 repr（含 secret）注入、fields 裸串崩、preflight 容器 code unhashable 崩、容器 agent 冒充身份。现全判定 fail-closed、已认领先 release、错误码判定。
5. awaiting/claimed 骑行/崩：approval_request_id 容器回吐、tool_name 容器进 purpose、active 非 dict 崩。现 id 判定读 None、tool 名文本判定。
6. provider 错误码骑行：error/finalize code 容器 repr 进异常消息、entry_ids 容器值照用、PermissionError 原文回吐。现 code 判定、entry id 判定、claim_ids 判定。
验证：守卫6绿；回归 vault c/20261227/b/c/runtime/wire/secret 46 passed（--noconftest 高载标注，CI终态为准）；ruff F,E9 净。
残留：存量坏行只清洗不回写不删（Hughes已批删，须备份+清单+CI绿轮，本线未删）；真 Vault 集群/真 OS 钥匙串/Windows/CI终态/常驻旧树未验。
