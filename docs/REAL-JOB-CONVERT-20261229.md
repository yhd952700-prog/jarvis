# 线4 真干一件活:docs convert 文件夹转 Markdown(2026-12-29)
认账三问:①真接通(非判定层) ②成熟代码直接用:python-docx MIT/openpyxl MIT/pypdf BSD-3/python-pptx MIT/odfpy Apache-2.0/Trafilatura Apache-2.0,经唯一提取权威 extract_document,许可证已在 pyproject+NOTICE,本批零复制零新依赖 ③真跑证据:守卫3绿+CLI真跑 converted=2 manifest sha256复算 True(见 journal)。
入口:python -m src.cli docs convert --src <文件夹> --out <输出>;产物每文件一份 .md + manifest.json(源/产物 sha256、字节、字数、失败记错不崩);输出在源内拒绝;上限500文件。
七帽自嘲:150判定堆山真活零接通是猪拱砖,本批才第一件真活;承诺:下一件活同标准(成熟代码+真跑证据),真后端估计2026-12-31至2027-01-02挂墙不变;盲抽:blind.docx 标题正文+csv 真转哈希对上。
未验:CI终态/全量conftest/Windows真机/工作台前端入口(后端CLI先行,前端体现待界面线)/Hughes目检/真PDF大文件。
