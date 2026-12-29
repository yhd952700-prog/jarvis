# RapidFuzz 真装真跑直接集成（巡逻改正版 2026-12-29）

认账三问：判定不算完成；能用开源代码就直接用；做不到认账停产
不交判定。本批是真接通层，不是判定层。

对象：rapidfuzz/rapidfuzz，MIT（隔离 venv 真装 4.0.1，wheel
dist-info/licenses/LICENSE 原文实读：Copyright (c) 2020-present
Max Bachmann、Copyright (c) 2011 Adam Cohen，MIT 全文在位）。
此前仅传递依赖（compliance/LICENSE-INVENTORY.md 在册 3.14.7），
本批升直接依赖，pyproject `rapidfuzz>=4.0.1`，NOTICE.md 登记，
SBOM/锁文件再生归合并协调员随锁更新（如实标注未在本批再生）。

真跑证据（隔离 /tmp venv，不动 Hughes 数据）：
- fuzz.ratio('贾维斯工作台','贾维斯工作臺') = 83.33
- process.extractOne 真命中 100.0
- 单出口 src/common/fuzzy_match.py：similarity / best_match，
  垃圾读 None 永不编分数，score_cutoff 真生效
- 守卫先红（ImportError 收集错）后绿 3 passed，--noconftest
  标注，终态以 CI 为准；ruff F,E9 净
- 盲抽：best_match('贾维斯', [...], cutoff=50) 命中
  ('贾维斯工作台', 90.0)；cutoff=True 读 None

三堆：已有更强——审批门/Space 隔离/花费上限等不变，difflib
仍管 unified_diff 与屏幕隐私对齐（不同职责不双写）；缺且值得
学已落地——模糊匹配真库单出口，搜索/名字容错将来接线只走
fuzzy_match；不学——整套当第二搜索权威、默认全库模糊扫无界。

七帽自嘲：主人分身——今天主人还搜不到容错结果，前端没接；
对手作者——人家 MIT 装上就跑，贾维斯此前 150 判定零接通；
证据法官——本批真跑数字在上，判定层冒充已打回；一年后维护者
——直接依赖升版须回归；红队——垃圾输入全 None；付费客户——
不为判定掏钱；路边野狗——看得出这次真装了。
承诺：模糊搜索接前端随真后端切换复核，估计 2026-12-31 至
2027-01-02 挂墙不变，本批不算老四条还账。
未验：CI 终态、全量 conftest、Windows 真机、前端接线、
Hughes 目检、锁文件/SBOM 再生。
贸易只是其中要干的活，不单列核心。
