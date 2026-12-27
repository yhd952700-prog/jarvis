# TEAM-CHECK 2026-12-27
团队对账适配残留面核查：apply="false" 真值照 apply、human_hold="false" 假人工接管、垃圾 records/page/sample_limit 崩整面、容器 title/space repr 骑行、assignee 容器崩、artifacts 裸串拆字。唯一权威 src/common/team_value.py，team_reconcile 全判定 fail-closed。守卫先红5后绿5，回归 dual team reconcile+summary 8 passed --noconftest，ruff F,E9 净。存量坏行只跳过不回写（删数据待 Hughes 批）。未验：CI终态、全量conftest、常驻旧树、Windows真机。
