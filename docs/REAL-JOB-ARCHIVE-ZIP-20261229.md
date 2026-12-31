# 真干活第八件：文件夹打包 ZIP（2026-12-29 线4）

认账三问：判定不算完成，本批真接通（后端+CLI，判定层0）；能用开源就用——
Python 标准库 zipfile（PSF License，CPython 自带）直接压缩，不自研归档格式，
零复制零新依赖；真跑证据见 journal。

入口：`python -m src.cli archive zip --src <文件夹> --out <输出.zip>`
递归打包（不跟符号链接，上限5000文件），坏文件记 failed 不崩，
输出在源内拒绝，非 .zip 拒绝。旁置 `<out>.manifest.json` 记逐文件
sha256/字节与 ZIP 自身 sha256，交付可逐字节核验。

未验：CI终态/全量conftest/Windows真机/Hughes目检/前端入口（随真后端复核，
估计2026-12-31至2027-01-02挂墙）。贸易只是其中要干的活，不单列核心。
