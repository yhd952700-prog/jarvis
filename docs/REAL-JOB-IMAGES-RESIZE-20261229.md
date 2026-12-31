# 真干活第七件：图片批量缩放（2026-12-29 线4）

认账三问：判定不算完成，本批真接通（后端+CLI，判定层0）；能用开源就用——
Pillow（HPND，已声明 pyproject+NOTICE）直接缩放/编码，不自研编解码，
零复制零新依赖；真跑证据见 journal。

入口：`python -m src.cli images resize --src <文件夹> --out <输出> [--max-width 1600]`
限最大宽保比例、绝不放大，png/jpg 保格式其余出 PNG，坏图记 failed 不崩，
输出在源内拒绝，上限 500 文件，manifest.json 记逐文件尺寸/sha256。
前端入口仍欠随工作台线；未验 CI 终态/全量 conftest/Windows/Hughes 目检。
承诺前端入口随真后端复核，估计 2026-12-31 至 2027-01-02 挂墙。
贸易只是其中要干的活，不单列核心。
