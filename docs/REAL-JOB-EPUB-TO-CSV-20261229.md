# REAL-JOB epub-to-csv 2026-12-29（线4第四十件）

文件夹 EPUB 书目元数据批量转一份 CSV，入口
`python -m src.cli epub to-csv --src <文件夹> --out <输出.csv>`。
每书一行（title/creator/language/identifier/publisher/date/
chapters/source，多作者 `; ` 连接，chapters 为 spine 章节数），
旁置 manifest.json 逐文件状态+sha256 与输出 sha256。坏包/无
container/无 OPF 记 failed、非 .epub skipped、输出在源内/
非 .csv 拒绝、上限 500 文件/100000 书。正文永不导出。
只读本地不联网。

认账三问：①真接通（后端+CLI，判定层 0）②Python 标准库
zipfile（PSF License，CPython 自带）直接开包 + 既有单出口
src.common.xml_parse.parse_xml（lxml，BSD-3-Clause，已声明、
硬化解析 DOCTYPE/实体拒绝）解析 container/OPF，零复制零新
依赖，不自研 EPUB/XML 解析 ③守卫先红（模块缺失收集错）后绿
2 passed，+tsv 邻居共 4 passed（--noconftest 标注，CI 终态
未验），ruff F,E9 净；盲抽 CLI 真跑 seed 20261229
converted=3 books=3 failed=1 中文名「盲抽书目.csv」真出、
manifest sha256 复算 True。配额满回收已合并干净
wiring37/38/39b+patrol takeover10 树（祖先+干净核验、分支保留）。
前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。
