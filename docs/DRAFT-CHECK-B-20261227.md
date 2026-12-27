# DRAFT-CHECK-B 20261227
技能草稿残留面（skill_learn build/submit/approve/reject/list/teach）；20261226 draft/support 已判定面未重做。
真缺陷：容器/None 输入崩 classify/scrub/build、孤代理 slug 编码崩、十万字无界；
extra_metadata 覆盖 origin/status/grade 且 secret 键落盘；篡改 grade（d/容器/None）批过启用；
status 容器 repr 回吐；list 篡改行崩；teach enabled="false" 读启用。
修复：唯一权威 src/common/draft_value.py 扩 draft_grade_or_none/record_metadata/clean_extra_metadata
（保留键与 secret 键丢弃、有界值、合法 auto_source_key/指纹/shingle 保活）；build 清洗脱敏封顶；
submit 形状判定零建单、extra 先清洗保留键后写；approve 只认 A/B；teach 只认真 True。
守卫 tests/test_draft_check_20261227.py 先红 11 后绿 11；回归 skill_learn_round2+守卫 19 passed
（--noconftest 高载标注，终态 CI）；ruff F,E9 净。存量坏行不回写不删。未验 CI/全量/常驻/Windows/真账号。
