# INBOX-CHECK 20261227
范围：统一收件箱本体/外部存储/分诊读面残留；email-check（Gmail 同步记录/策略 verdict/拼写）、mail-check-b、dedupe/ttl 已判定面未重做。探针只临时目录先实证。判定唯一权威 `src/common/inbox_value.py`。
真缺陷：1 persist/claim 容器 channel/id/sender/text/owner/space repr（含 secret）落盘、十万字标题、read="false" 读已读、未知 channel/source 造假计数——现 exact 有界词表判定垃圾 ValueError 零写入。2 update 任意字段改 owner/space/channel——现只许 triage/read，triage secret 键/超长草稿拒绝。3 存储重复键后者胜+secret 额外键骑行+无界读——现严格 JSON 重复键/NaN 整文件拒绝、64MB 有界、行清洗封顶。4 待确认/外部容器 repr 骑行、假 channel、created 容器、read 假值串——现清洗。5 假 root is_root/standalone="false" 绕 Space/无主通知门、sees 异常——现只认真 True、异常 fail-closed。6 dedupe 容器 key str 匹配、legacy 裸串逐字拆——现 exact key、裸串一个 id。7 分诊 _item 容器 category/draft/receipt、needs="false"、裸串 reasons、垃圾 status——现 clean_triage；发送失败原文回吐改中性。
验证：守卫先红 6 后绿 6；窄回归守卫+inbox+cap02+v10+archive+dedup-q+filter-b 53 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真渠道。
