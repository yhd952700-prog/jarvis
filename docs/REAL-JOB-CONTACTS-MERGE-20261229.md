# 真干活第二十九件：名片合并（2026-12-29）

入口 `python -m src.cli contacts merge --src <文件夹> --out <输出.vcf>`。
文件夹 .vcf 名片合并成一份，按 UID 去重（无 UID 按姓名+邮箱+电话
归一），首份胜、重复计数不静默丢，坏 .vcf 记 failed 不崩不造假，
非 .vcf skipped，输出在源内/非 .vcf 拒绝，上限 500 文件/10000 张，
旁置 manifest.json 逐文件源 sha256 + 输出 sha256。

认账：真接通（后端+CLI，判定层 0）；vobject（Apache-2.0，
pyproject+NOTICE 已声明）直接解析/序列化，零复制零新依赖，
不自研名片解析。前端入口仍欠随工作台线。贸易只是其中要干的
活，不单列核心。未验：CI 终态、全量 conftest、Windows 真机、
Hughes 目检、前端入口。
