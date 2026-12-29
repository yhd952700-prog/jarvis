# 真活第二十二件：YAML 批量转 JSON（2026-12-29）
入口 `python -m src.cli yaml to-json --src <文件夹> --out <输出文件夹>`。
解析走既有单出口 `src.common.yaml_value.parse_yaml_text`（PyYAML，MIT，pyproject 已声明；SafeLoader、别名/重复键拒绝、有界），不自研解析，零复制零新依赖。每文件一份 JSON + manifest.json 逐文件 sha256；坏 YAML 记 failed 不崩不造假，非 yaml/yml skipped，输出在源内拒绝，上限500，重名 _2。前端入口仍欠随工作台线，不撞 workbench-ui 单例。贸易只是其中要干的活，不单列核心。
