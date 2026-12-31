# 真干活第三十四件：GeoJSON 要素批量转 CSV（2026-12-29）

入口：`python -m src.cli geojson to-csv --src <文件夹> --out <输出.csv>`

文件夹内 .geojson/.json 的 FeatureCollection 要素与裸 Feature
逐个一行（id/geometry_type/lon/lat/name/properties 紧凑 JSON/
source，文档序；lon/lat 只填 Point，其余几何不造假坐标），
旁置 manifest.json 逐文件要素数+sha256 与输出 sha256。
非 GeoJSON/无要素文件记 failed 不崩不造假行，非
.geojson/.json skipped，输出在源内/非 .csv 拒绝，上限
500 文件/100000 要素。只读本地文件不联网。

认账三问：①真接通（后端+CLI，判定层 0）②既有单出口
src.common.json_codec（pydantic-core MIT 解析 / orjson 序列化，
已声明）直接解析，零复制零新依赖，不自研 JSON 解析
③守卫先红后绿（--noconftest 标注，CI 终态未验），盲抽 CLI
真跑见 JOURNAL-real-job-wiring34-20261229.md。
前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。
