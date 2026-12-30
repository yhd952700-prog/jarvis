# 真活47 desktop-to-csv 2026-12-29
文件夹 .desktop 启动器批量转 CSV（source/name/type/categories/terminal/has_exec/has_url），
manifest.json 逐文件状态+sha256。入口 `python -m src.cli desktop to-csv --src <文件夹> --out <输出.csv>`。
stdlib configparser（PSF）直接解析，零新依赖。Exec/URL 值永不导出防密钥入表；
坏文件 failed 只记异常类名，输出在源内拒绝，上限500。catalog 同批 46→47（api_pending，501不造假）。
半成品标欠账：前端入口未接、未推公开，不算还账。门槛总评/单题/维度满分才过。
