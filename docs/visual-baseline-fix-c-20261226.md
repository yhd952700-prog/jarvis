# visual-baseline fix-c 2026-12-26

Batch C registry dumping + jargon (34-item 11,12,13).
Shape unchanged: three zones, entries, tab layout untouched.
11: engineering registry cards (智能辅助/经营/安全/技术 under
tasks, 办公/生活 under calendar, 办公/数据/创作/音乐 under
files, 智能辅助 under memory) no longer dump under the owner
pages; they live in one collapsed 更多工具（高级） fold at the
page bottom, capability kept, fold open state survives
re-render. 12: registry copy plain words — 入口登记面/唯一权威/
Hermes 有界层/存量权威/核登记/差分隐私预算/未建登记 and
CRDT/Alembic/OTel/混沌 titles rewritten for the owner.
13: 添加演示文件 demo entry deleted (host handler and demo
file state removed); files empty state points at real files.
True-click desktop+mobile: menu→日历→任务 fold collapsed
(registry not visible), open fold (经营工具 visible), files
tab no demo entry, pageerror 0, overflow 0.
Evidence: jarvis-2.0-programme/fix-c-20261226/. CI final judge.
