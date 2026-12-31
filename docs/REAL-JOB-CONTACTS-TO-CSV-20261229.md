# 第十七件真活 contacts to-csv (2026-12-29)
认账三问: 真接通(后端+CLI,判定0); vobject Apache-2.0 已声明 pyproject+NOTICE 直接解析零复制零新依赖不自研vCard解析; 真跑见 journal.
入口: python -m src.cli contacts to-csv --src <文件夹> --out <输出.csv>
文件夹 .vcf 递归批量转一份 CSV(name/phones/emails/org/title/source, 多电话多邮箱分号连), manifest.json 逐文件 contacts/sha256+输出 sha256, 坏卡记 failed 不崩不造假行, 非 vcf skipped, 输出在源内/非 .csv 拒绝, 上限 500 文件.
未验: CI终态/全量conftest/Windows真机/Hughes目检/前端入口(随工作台线,估计2026-12-31至2027-01-02挂墙).
