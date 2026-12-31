# 真干活第三十五件：HAR 抓包批量转 CSV（2026-12-29）

入口：`python -m src.cli har to-csv --src <文件夹> --out <输出.csv>`

文件夹 .har 逐条请求一行（started/method/url/status/status_text/
mime_type/response_bytes/time_ms/source），旁置 manifest.json 逐文件
条数+sha256 与输出 sha256。隐私构造：headers/cookies/postData 永不
导出，URL 查询串剥掉，抓包里的 token 进不了 CSV。坏/无条目记
failed 不崩不造假行，非 .har skipped，输出在源内/非 .csv 拒绝，
上限 500 文件/100000 条。只读本地不联网。

成熟代码：既有单出口 src.common.json_codec（pydantic-core MIT
解析 / orjson 序列化，已声明）直接解析，零复制零新依赖，
不自研 JSON 解析。前端入口仍欠随工作台线。
