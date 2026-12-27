# TEAM-CHECK 2026-12-27
团队对账适配残留面核查：apply="false" 真值照 apply、human_hold="false" 假人工接管、垃圾 records/page/sample_limit 崩整面、容器 title/space repr 骑行、assignee 容器崩、artifacts 裸串拆字。唯一权威 src/common/team_value.py，team_reconcile 全判定 fail-closed。守卫先红5后绿5，回归 dual team reconcile+summary 8 passed --noconftest，ruff F,E9 净。存量坏行只跳过不回写（删数据待 Hughes 批）。未验：CI终态、全量conftest、常驻旧树、Windows真机。

## 续批 b（2026-12-27）
双引擎 team summary 契约残留面（envelope/build/unwrap/client/sidecar/judge）：容器 space repr（含 secret）进信封、天文 space 照收、unhashable method 崩、未知 method 回吐、裸串 params 崩、secret 键 params 进 IPC、非映射 response/error 崩、容器 error repr 回吐、transport/sidecar 异常原文回吐、垃圾信封骑行 sidecar、非映射 outcome 崩。判定扩唯一权威 src/common/team_value.py（judged_team_space/method/params、team_error_parts，委托 failure_value 不另立副本），全 fail-closed、垃圾零触达 sidecar、真 TS 拒绝仍 typed。守卫先红4后绿4，回归 team 首批+本批 9 passed --noconftest 高载标注，ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI终态、全量conftest、常驻旧树、真 sidecar、Windows真机。
