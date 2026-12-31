# 真干活第十件：重复文件扫描（只报告不删）2026-12-29

- 入口：`python -m src.cli files duplicates --src <文件夹> --out <report.json>`
- 成熟代码直接用：Python 标准库 `hashlib` SHA-256（PSF License，CPython 自带），零复制零新依赖，不自研哈希。
- 行为：递归扫描（不跟符号链接，上限 10000 文件），相同字节分组，报告 duplicate_groups/duplicate_files/reclaimable_bytes 与逐组 sha256/文件清单；读不了记 failed 不崩；报告在源内拒绝、非 .json 拒绝。只报告，绝不删除或移动，删留主人决定。
- 真跑证据：守卫先红（ModuleNotFound）后绿 2 passed，+unzip 邻居共 4 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净；盲抽 CLI seed20261229 scanned=3、duplicate_groups=1、reclaimable_bytes=5000、sha256 复算 True（系统 python 缺 prometheus_client 改 tools-venv 盲抽，如实记录）。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口。
