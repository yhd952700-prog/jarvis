# Real job 18: calendar (.ics) folder to CSV (2026-12-29)
认账三问: 真接通(后端+CLI,判定0); vobject Apache-2.0已声明pyproject+NOTICE直接解析iCalendar零复制零新依赖不自研解析; 真跑守卫红转绿+盲抽CLI。
入口 `python -m src.cli calendar to-csv --src <文件夹> --out <输出.csv>`: 每VEVENT一行(summary/start/end/location/description/uid/source)+manifest.json逐文件events/sha256, 坏ics记failed不崩不造假行, 非ics skipped, 输出在源内/非.csv拒绝, 上限500。
前端入口仍欠随工作台线。未验 CI终态/全量conftest/Windows/Hughes目检/前端入口。贸易只是其中要干的活。
