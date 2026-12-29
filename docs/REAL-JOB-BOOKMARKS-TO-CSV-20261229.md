# 真干活第三十件：浏览器书签转 CSV（2026-12-29）

入口 `python -m src.cli bookmarks to-csv --src <文件夹> --out <输出.csv>`。
文件夹 .html/.htm 浏览器书签导出（Netscape 格式，Chrome/Firefox/Edge
通用）批量转一份 CSV，每书签一行（title/url/folder 文件夹路径/
add_date/source），按 URL 去重首份胜、重复计数不静默丢，无书签
链接的文件记 failed 不崩不造假行，非 html skipped，输出在源内/
非 .csv 拒绝，上限 500 文件/10000 书签，旁置 manifest.json
逐文件源 sha256 + 输出 sha256。

认账：真接通（后端+CLI，判定层 0）；Python 标准库 html.parser
（PSF License，CPython 自带）直接解析，零复制零新依赖，不自研
HTML 解析。前端入口仍欠随工作台线，不撞 workbench-ui 单例。
贸易只是其中要干的活，不单列核心。未验：CI 终态、全量
conftest、Windows 真机、Hughes 目检、前端入口。
