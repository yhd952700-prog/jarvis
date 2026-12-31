# 真干活第十五件: Markdown文件夹批量转HTML
入口: `python -m src.cli docs html --src <文件夹> --out <输出文件夹>`
成熟代码: markdown-it-py (MIT, pyproject已声明>=4.0.0) 直接渲染, 零复制零新依赖, 不自研Markdown解析. 原始HTML默认转义防注入.
产物: 每文件一份独立HTML(utf-8) + manifest.json(逐文件源/产物sha256, 坏UTF-8记failed不崩, 非Markdown记skipped, 输出在源内拒绝, 上限500, 重名_2去重).
前端入口仍欠随工作台线. 未验CI终态/全量conftest/Windows/Hughes目检.
