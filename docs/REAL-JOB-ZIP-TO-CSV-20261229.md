# 真干活第四十三件：文件夹 ZIP 归档成员清单批量转 CSV

入口：`python -m src.cli zip to-csv --src <文件夹> --out <输出.csv>`

每成员一行（archive/member/type/size/compressed_size/modified/mode），
旁置 manifest.json 逐文件状态+sha256 与输出 sha256。坏包/空包记
failed 不崩不造假行，非 .zip skipped，输出在源内/非 .csv 拒绝，
上限 500 文件/100000 成员。不解包，成员内容永不导出。只读本地不联网。

认账三问：①真接通（后端+CLI，判定层 0）②Python 标准库 `zipfile`
（PSF License，CPython 自带）直接读成员，零复制零新依赖，不自研
ZIP 解析 ③守卫先红（模块缺失）后绿 2 passed，+tar 邻居共
4 passed（--noconftest 标注，CI 终态未验），ruff F,E9 净；盲抽
CLI 真跑 seed 20261229 converted=3 members=12 failed=1 中文名
「盲抽压缩.csv」真出、manifest sha256 复算 True。

前端入口仍欠随工作台线，不撞 workbench-ui 单例。隔离临时数据，
不花钱不对外。贸易只是其中要干的活，不单列核心。
未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口。
