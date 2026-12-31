# REAL-JOB mbox-to-csv 2026-12-29（线4第三十七件）

文件夹 .mbox 邮件包批量转一份 CSV，入口
`python -m src.cli mbox to-csv --src <文件夹> --out <输出.csv>`。
每封一行（date/from/to/subject/attachments/message_id/source），
按 Message-ID 去重首份胜重复计数，旁置 manifest.json 逐文件
消息数+sha256 与输出 sha256。隐私构造：正文永不导出，只出
表头与附件计数。坏/无消息记 failed、非 .mbox skipped、输出在
源内/非 .csv 拒绝、上限 500 文件/100000 封。只读本地不联网，
源 create=False 只读打开。

认账三问：①真接通（后端+CLI，判定层 0）②Python 标准库
mailbox+email（PSF License，CPython 自带）直接解析，零复制
零新依赖，不自研邮件包解析 ③守卫先红（ModuleNotFound）后绿
2 passed，+opml 邻居共 4 passed（--noconftest 标注，CI 终态
未验），ruff F,E9 净；盲抽 CLI 真跑 seed 20261229
converted=3 messages=7 failed=1 中文名「盲抽邮件包.csv」真出、
正文 SECRET 零泄漏、manifest sha256 复算 True。
前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。
