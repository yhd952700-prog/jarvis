# 真干活第三十八件：文件夹 plist 批量转 JSON（2026-12-29）

入口：`python -m src.cli plist to-json --src <文件夹> --out <输出文件夹>`

- 解析用 Python 标准库 `plistlib`（PSF License，CPython 自带），
  XML 与二进制 plist 同一入口，零复制零新依赖，不自研解析。
- 日期/数据/UID 用带标签对象导出（`$date`/`$data_base64`/`$uid`），
  不静默压扁或丢弃。
- 每份转一份 `.json`，旁置 `manifest.json` 逐文件源/输出 sha256；
  坏文件记 failed 不崩不造假，非 .plist skipped，输出在源内拒绝，
  上限 500 文件。只读本地不联网，隔离临时数据。
- 前端入口仍欠随工作台线，不撞 workbench-ui 单例。
- 未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口。
