# 真干活第十六件: XLSX文件夹逐表导出CSV
入口: `python -m src.cli sheets to-csv --src <文件夹> --out <输出文件夹>`
成熟代码: openpyxl (MIT, pyproject已声明>=3.1.0,<4.0.0, NOTICE在册) 直接解析, CSV走标准库, 零复制零新依赖, 不自研XLSX解析.
产物: 每表一份 `<stem>__<sheet>.csv` + manifest.json(逐表源/产物sha256/行数, 坏工作簿记failed不崩不造假, 非xlsx记skipped, 输出在源内拒绝, 上限500, 重名_2去重, 尾空单元格/尾空行裁掉).
附带: sheets_job去掉对convert_job的导入链(本地原子写/哈希), 稀疏树可独立导入.
前端入口仍欠随工作台线. 未验CI终态/全量conftest/Windows/Hughes目检.
