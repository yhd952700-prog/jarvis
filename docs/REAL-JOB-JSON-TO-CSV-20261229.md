# Real job 20: JSON records (.json/.jsonl) folder to CSV (2026-12-29)
认账三问: 真接通(后端+CLI,判定0); 解析走既有src.common.json_codec单出口(pydantic-core MIT解析/orjson序列化,已声明在册)零复制零新依赖不自研JSON解析; 真跑守卫红转绿+盲抽CLI。
入口 `python -m src.cli json to-csv --src <文件夹> --out <输出.csv>`: .json单对象/对象列表+.jsonl逐行对象, 列=字段并集(首见序)+source, 嵌套值紧凑JSON文本, manifest.json逐文件sha256, 坏文件记failed/坏行记failed_lines不崩不造假行, 非json/jsonl skipped, 输出在源内/非.csv拒绝, 上限500文件。
前端入口仍欠随工作台线。未验 CI终态/全量conftest/Windows/Hughes目检/前端入口。贸易只是其中要干的活。
