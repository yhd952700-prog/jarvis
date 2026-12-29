# Real job 6: PDF split (2026-12-29)

认账三问：判定不算完成，本批真接通（后端+CLI，判定层 0）；能用开源就用——pypdf（BSD-3-Clause，已声明 pyproject+NOTICE）直接拆页，不自研 PDF 解析，零复制零新依赖；真跑证据见 journal。

入口：`python -m src.cli pdf split --src <文件夹> --out <输出文件夹>`

文件夹 PDF 按名逐页拆成 `<stem>_p001.pdf` 单页文件 + manifest.json（逐页 output sha256/字节，坏/加密 PDF 记 failed 不崩不造假页，输出在源内拒绝，上限 500 文件）。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口（随真后端/工作台线，估计 2026-12-31 至 2027-01-02 挂墙）。贸易只是其中要干的活，不单列核心。
