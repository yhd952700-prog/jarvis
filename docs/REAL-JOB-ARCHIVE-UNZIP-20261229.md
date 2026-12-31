# 真干活第九件：ZIP 安全解压（2026-12-29）

- 入口：`python -m src.cli archive unzip --src <压缩包.zip> --out <输出文件夹>`
- 成熟代码：Python 标准库 `zipfile`（PSF License，CPython 自带）直接解压，零复制零新依赖，不自研归档解析。
- 安全：`../` 与绝对路径条目阻断并记 manifest，绝不写出输出文件夹；条目上限 5000、总大小上限 2GiB；坏条目记 failed 不崩；包内符号链接不重建为链接。
- 产物：解压文件 + `manifest.json`（逐文件 sha256/字节、extracted/blocked/failed 计数）。
- 守卫：`tests/test_real_job_archive_unzip_20261229.py` 先红（ImportError）后绿 2 passed；邻居 zip 守卫共 4 passed（`--noconftest` 标注，终态以 CI 为准）。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口（随工作台线，不撞 workbench-ui 单例）。
