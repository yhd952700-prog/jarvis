# 真干活第四十四件：证书清单转 CSV（2026-12-29）

入口：`python -m src.cli cert to-csv --src <文件夹> --out <输出.csv>`

文件夹 X.509 证书（.pem/.crt/.cer/.der，含 PEM 链多证书）批量转
一份 CSV，每证一行（source/subject/issuer/serial/not_before/
not_after/sans/is_ca），旁置 manifest.json 逐文件状态+sha256 与
输出 sha256。私钥文件记 failed、内容永不导出；坏文件记 failed
不崩不造假行，非证书后缀 skipped，输出在源内/非 .csv 拒绝，
上限 500 文件/100000 证。只读本地不联网。

认账三问：①真接通（后端+CLI，判定层 0）②cryptography
（Apache-2.0/BSD，已声明直接依赖）直接解析，零复制零新依赖，
不自研 X.509 解析 ③守卫先红后绿 2 passed、+zip 邻居共
4 passed（--noconftest 标注，CI 终态未验），盲抽 CLI 真跑
converted=3 certificates=3 failed=1 中文名「盲抽证书.csv」
真出、manifest sha256 复算 True。

前端入口仍欠随工作台线，不撞 workbench-ui 单例。未验：CI
终态、全量 conftest、Windows 真机、Hughes 目检、前端入口。
贸易只是其中要干的活，不单列核心。
