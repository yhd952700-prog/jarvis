# 删除线清单（2026-12-27，Hughes令删）
备份：本地分支 backup/badrows-delete-20261227 指向删前 integration 头，可回滚。
1. 存量坏行：盘点实盘——Hughes未正式安装，无常驻生产库；workspace 内 .db 均为临时测试库（.tmp-backup-test 等），非存量数据，不删用户数据。坏行读面清洗/跳过已由各核查批 fail-closed 落地；真安装后如有坏行，按备份+清单再删。实删 0 行，如实记。
2. 旧接口五项（R1c）：扩 GET /v1/owner/usage/events?member=（根查任意成员、成员只查自己，同旧面 require_visible），迁 acceptance 两脚本+negtests，删 GET /v1/accounts/{principal}/usage/events，openapi/client 配套（ops 1135→1134）。运行时计数零积累，依据静态零引用+回归（同 R1a/R1b 口径，Hughes已批方向+令删）。
3. 重复库 libs/jarvis-core（11文件）：生产零引用，删库+Dockerfile COPY+doc-lint/scancode 路径+libs自家测试；breaker 测试保留 src 面。src/resilience 注释历史提及保留。
未验：CI终态、全量conftest、Windows真机、真账号、acceptance真跑。
