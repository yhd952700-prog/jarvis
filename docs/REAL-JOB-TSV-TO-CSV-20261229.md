# REAL-JOB tsv-to-csv 2026-12-29（线4第三十九件）

文件夹 TSV（.tsv/.tab）批量合并转一份 CSV，入口
`python -m src.cli tsv to-csv --src <文件夹> --out <输出.csv>`。
列为各文件表头并集（首见序，缺格留空不造假）加 source 列，
旁置 manifest.json 逐文件行数+sha256 与输出 sha256。坏/空文件
记 failed、非 TSV skipped、输出在源内/非 .csv 拒绝、上限
500 文件/100000 行。只读本地不联网。

认账三问：①真接通（后端+CLI，判定层 0）②Python 标准库
csv（PSF License，CPython 自带）tab 分隔直接解析/写出，零复制
零新依赖，不自研 TSV 解析 ③守卫先红（ModuleNotFound）后绿
2 passed，+plist 邻居共 4 passed（--noconftest 标注，CI 终态
未验），ruff F,E9 净；盲抽 CLI 真跑 seed 20261229
converted=3 rows=10 failed=1 中文名「盲抽表格.csv」真出、
manifest sha256 复算 True。
前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。
