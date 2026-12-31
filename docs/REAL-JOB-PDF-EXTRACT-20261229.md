# 真干活第十二件 PDF批量抽文本 20261229
认账三问:①判定不算完成,本批真接通(后端+CLI,判定层0) ②能用开源就用:pypdf(BSD-3-Clause,pyproject已声明 pypdf>=5.0.0)直接抽文本层,不自研PDF解析,零复制零新依赖 ③真跑证据:守卫先红2后绿,邻居pdf merge/split共6 passed(--noconftest标注);盲抽CLI extracted=2 failed=1 中文名txt真出 manifest sha复算True。
入口: python -m src.cli pdf extract --src <文件夹> --out <输出文件夹>
坏/加密PDF记failed不崩不造假文本,输出在源内拒绝,上限500,manifest逐文件pages/chars/sha256。
未验:CI终态/全量conftest/Windows真机/Hughes目检/前端入口。承诺前端入口随真后端/工作台线接,估计2026-12-31至2027-01-02挂墙。
