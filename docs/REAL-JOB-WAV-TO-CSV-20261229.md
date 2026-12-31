# 真干活第四十一件：文件夹 WAV 音频清单批量转 CSV

入口：`python -m src.cli wav to-csv --src <文件夹> --out <输出.csv>`

每轨一行（source/channels/sample_rate/sample_width_bytes/frames/
duration_seconds/compression），旁置 manifest.json 逐文件状态+sha256
与输出 sha256。坏 WAV 记 failed 不崩不造假行，非 .wav skipped，
输出在源内/非 .csv 拒绝，上限 500 文件/100000 轨。音频样本永不导出。
只读本地不联网。

认账三问：①真接通（后端+CLI，判定层 0）②Python 标准库 `wave`
（PSF License，CPython 自带）直接读头，零复制零新依赖，不自研
WAV 解析 ③守卫先红（模块缺失）后绿 2 passed，+epub 邻居共
4 passed（--noconftest 标注，CI 终态未验），ruff F,E9 净；盲抽
CLI 真跑 seed 20261229 converted=3 tracks=3 failed=1 中文名
「盲抽音频.csv」真出、manifest sha256 复算 True。

前端入口仍欠随工作台线，不撞 workbench-ui 单例。隔离临时数据，
不花钱不对外。贸易只是其中要干的活，不单列核心。
未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口。
