# 线4真干活第三件 PDF合并 2026-12-29
认账三问:①判定不算完成,本批真接通才算 ②能用开源就用:pypdf(BSD-3-Clause,已声明pyproject+NOTICE)直接用,不自研PDF解析/合并 ③真跑证据:真造PDF真合并,页数/manifest sha复算。
做了什么:src/documents/pdf_job.py merge_pdfs 文件夹PDF按名合并+manifest(逐文件页数/sha,坏/加密PDF记failed不崩,输出在源内拒绝);CLI入口 pdf merge --src --out;修cli分发漏pdf命令。
层级:真接通(后端+CLI),前端入口未接(撞workbench-ui单例不硬撞,随工作台线)。
验证:守卫先红2后绿2,窄回归pdf+images+convert 5 passed 2 failed(convert因sparse缺sidecar环境失败非本批,--noconftest标注,终态以CI为准),ruff F,E9净。盲抽CLI merged=2 total_pages=5 sha复算True。
七帽自嘲:主人分身/对手作者/证据法官/一年后维护者/红队/付费客户/路边野狗——150判定堆山真活才第三件,前端没接主人日常还点不到,老四条全欠。
承诺:前端入口随真后端/工作台线接,估计2026-12-31至2027-01-02挂墙不变。
未验:CI终态/全量conftest/Windows真机/Hughes目检/真账号。
贸易只是其中要干的活,不单列核心。
