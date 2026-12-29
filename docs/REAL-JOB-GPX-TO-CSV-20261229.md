# 真干活第三十三件：GPX 轨迹批量转 CSV（2026-12-29）

入口：`python -m src.cli gpx to-csv --src <文件夹> --out <输出.csv>`

文件夹内 .gpx 的航点/轨迹点/路线点逐点一行
（kind/track/name/lat/lon/ele/time/source，文档序、命名空间
无关），旁置 manifest.json 逐文件点数+sha256 与输出 sha256。
坏/无点文件记 failed 不崩不造假行，非 .gpx skipped，输出在
源内/非 .csv 拒绝，上限 500 文件/100000 点。

认账三问：①真接通（后端+CLI，判定层 0）②既有单出口
src.common.xml_parse.parse_xml（lxml BSD-3-Clause 已声明、
硬化解析）直接解析，零复制零新依赖，不自研 XML 解析
③守卫先红后绿 2 passed（--noconftest 标注，CI 终态未验），
盲抽 CLI 真跑 seed 20261229 converted=3 points=9 failed=1
中文名「盲抽轨迹.csv」真出 manifest sha256 复算 True。
前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。
