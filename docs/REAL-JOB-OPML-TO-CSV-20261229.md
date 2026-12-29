# Real job 36: OPML outlines to CSV (2026-12-29)

Folder of `.opml` subscription outlines -> one CSV, entry
`python -m src.cli opml to-csv --src <文件夹> --out <输出.csv>`.
Each feed outline one row (title/folder/xml_url/html_url/type/source),
folder outlines contribute path only, dedupe by xml_url first wins
duplicates counted, bad/no-feed files recorded failed, non-opml
skipped, output in source / non-csv refused, caps 500 files /
100000 outlines, side `manifest.json` per-file outlines + sha256
and output sha256. Local files only, no network.

认账三问：①真接通（后端+CLI，判定层 0）②既有单出口
`src.common.xml_parse.parse_xml`（lxml BSD-3-Clause，已声明，
硬化解析 DOCTYPE/实体拒绝）直接解析，零复制零新依赖，
不自研 XML 解析 ③守卫先红（ModuleNotFound）后绿 2 passed，
+har 邻居共 4 passed（--noconftest 标注，CI 终态未验），
ruff F,E9 净；盲抽 CLI 真跑 seed 20261229 converted=3
outlines=10 failed=1 中文名「盲抽订阅.csv」真出、
manifest sha256 复算 True。

前端入口仍欠随工作台线，不撞 workbench-ui 单例。隔离临时
数据，不花钱不对外。贸易只是其中要干的活，不单列核心。
未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
前端入口。
