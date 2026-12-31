# INBOX-CHECK-B 20261228
范围：收件箱残留新形状；20261227 首批已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/inbox_value.py`，影子/拆分 secret 委托 org 权威、命名空间委托 principal、Windows 茎委托 path，不另立副本。24 家嘲讽常开到变态真狠，本批还账点：收件身份换个拼写就是第二个、secret 换分隔符就进标题/回执。
真缺陷与修复：1 命名空间/ADS/编码/Windows/穿越/PUA/行首标记 id 与裸 id 并存，删除/去重够不着——现拒绝，复合 channel:conversation:id、llama3:8b、café/中文保留，全角折叠为一。2 bot/space_id/owner_account_id 第二身份照骑隔离面——现按 id 判定，写拒绝读丢弃。3 标题/发件人/分诊标签拆分 secret 与影子字形照骑——现拒绝/读空，docs/guide: intro 保留。4 dedupe 行 seen_at/ttl 原样骑行（容器/secret）——现判定，垃圾读 None，ttl 封顶 7 天。5 数字 created_at 远未来/负数照读新鲜、-0.0 非规范——现封顶 now+7 天、负拒绝、-0.0 归一。6 send_receipt 值面拆分 secret/影子键骑行——现整回执读 None。
验证：守卫 `tests/test_inbox_check_b_20261228.py` 先红 5 后绿 5；窄回归本批+首批+triage+cap02+v10 **45 passed**（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间/别名/编码收件 id 与 space/owner/bot 第二身份今后拒绝，存量此类行读面跳过/丢弃。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真渠道。
