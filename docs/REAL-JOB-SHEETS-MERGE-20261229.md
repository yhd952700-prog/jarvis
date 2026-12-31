# 真活第四件：表格合并 2026-12-29

认账三问：①判定不算完成，本批真接通（后端+CLI，判定层 0）②能用开源就用：openpyxl（MIT，已声明 pyproject+NOTICE 在册）直接读写 XLSX，CSV 走标准库，零复制零新依赖，不自研解析 ③真跑证据见下。

做了什么：文件夹 xlsx/csv 按名合并成一本工作簿（每文件一表，表名消毒去重），坏表格记 failed 不崩不造假表，输出在源内拒绝，上限 500 文件，manifest.json 记逐文件行数/sha256。入口 `python -m src.cli sheets merge --src <文件夹> --out <输出.xlsx>`。前端入口仍欠随工作台线，不撞 workbench-ui 单例。贸易只是其中要干的活，不单列核心。

验证：守卫先红（ModuleNotFound）后绿 2 passed（`--noconftest` 标注，终态以 CI 为准）；邻居 pdf 守卫因 tools-venv 缺 pypdf 环境失败非本批；ruff F,E9 净。盲抽 CLI 真跑 merged=2、total_rows=9、表名 cities/prices、manifest sha256 复算 True。途中 CLI 替换撞第一处 return 1 致 IndentationError，盲抽抓到已修。

自嘲：真活才第四件，前端没接主人日常还点不到；150 判定堆山猪拱砖的账还没清；配额满回收旧树、稀疏树撞配额；CI 红/真后端没接/Windows 没验/正式包没有/Release 为零老四条全欠。承诺前端入口随真后端/工作台线接，估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还老四条。未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检。
