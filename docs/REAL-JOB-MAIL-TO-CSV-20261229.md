# Real job 19: mail (.eml) folder to CSV (2026-12-29)
认账三问: 真接通(后端+CLI,判定0); Python标准库email(PSF,CPython自带)直接解析零复制零新依赖不自研邮件解析; 真跑守卫红转绿+盲抽CLI。
入口 `python -m src.cli mail to-csv --src <文件夹> --out <输出.csv>`: 每封一行(date/from/to/subject/attachments/snippet/message_id/source)+manifest.json逐文件sha256, 附件只计数不提取, 坏eml记failed不崩不造假行, 非eml skipped, 输出在源内/非.csv拒绝, 上限500。
前端入口仍欠随工作台线。未验 CI终态/全量conftest/Windows/Hughes目检/前端入口。贸易只是其中要干的活。
